# Copyright 2025 Google LLC
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.
"""Claude through the Claude Code CLI (`claude -p`).

The CLI runs with every built-in tool and MCP server off and its own system
prompt replaced, so the model sees only what OSS-Fuzz-gen sends: a plain chat.
Tools stay with the agents (`<bash>` tags for the text agents, function calls
parsed from `<tool_call>` tags for the ADK agents).
"""

import asyncio
import json
import logging
import os
import re
import shutil
import subprocess as sp
import tempfile
import threading
import uuid
from typing import AsyncGenerator, Optional

from google.adk.models.base_llm import BaseLlm
from google.adk.models.llm_request import LlmRequest
from google.adk.models.llm_response import LlmResponse
from google.genai import types

logger = logging.getLogger(__name__)

# Seconds one CLI call may take.
TIMEOUT = 1800

_cost_lock = threading.Lock()
# Dollars spent and calls made by this process, as the CLI reports them
# (run_one_experiment.run records each function's share in cost.json).
total_cost_usd = 0.0
total_calls = 0


class ClaudeCliError(Exception):
  """The CLI failed or returned an error result."""


class ClaudeCliRefusal(Exception):
  """The model's safeguards refused the message. Not a ClaudeCliError: the
  same message is refused again, so retrying it is no use."""


# The model a refused session goes on with: what the CLI's own refusal
# fallback picks for UnitFuzz's agentsys sessions (`model_refusal_fallback`,
# scope session). Started with --setting-sources '' and resumed per turn, our
# sessions get `model_refusal_no_fallback` instead, so the switch is made here.
# It is the last resort: see REFUSAL_RETRIES.
REFUSAL_FALLBACK = {'claude-sonnet-5-5': 'claude-sonnet-5'}

# Times a refused message is sent again, from the session as it was before
# the message, before ClaudeCliRefusal is raised. The safeguard stops replies
# at random (`reasoning_extraction`; the same turn, resent, mostly passes),
# but the CLI writes the stop into the session, and a resend that carries it
# is stopped again. So the session file is cut back first.
REFUSAL_RETRIES = 3

# The CLI's --effort for every call ('' leaves the CLI's default).
EFFORT = 'low'


def _session_file(session: str, cwd: str) -> str:
  config = os.environ.get('CLAUDE_CONFIG_DIR') or os.path.expanduser(
      '~/.claude')
  project = re.sub(r'[^A-Za-z0-9]', '-', cwd)
  return os.path.join(config, 'projects', project, f'{session}.jsonl')


def _claude_bin() -> str:
  path = shutil.which('claude')
  if not path:
    raise ClaudeCliError('claude (the Claude Code CLI) is not on PATH')
  return path


def run(prompt: str,
        model: str,
        system: str = '',
        session: Optional[str] = None,
        resume: bool = False) -> str:
  """Sends |prompt| and returns the reply text.

  With |session|, the call starts that session (|resume| False) or continues
  it (|resume| True), so the CLI keeps the history. A refused message is sent
  again REFUSAL_RETRIES times, each from the session as it was before it.
  """
  # An empty directory: nothing of the caller's tree (CLAUDE.md, settings) is
  # loaded, and sessions are stored apart from the user's own.
  cwd = os.path.join(tempfile.gettempdir(), 'ofg-claude-cli')
  os.makedirs(cwd, exist_ok=True)
  path = _session_file(session, os.path.realpath(cwd)) if session else ''
  before = os.path.getsize(path) if path and resume and os.path.exists(
      path) else 0
  for attempt in range(REFUSAL_RETRIES + 1):
    try:
      return _run_once(prompt, model, system, session, resume, cwd)
    except ClaudeCliRefusal:
      if attempt == REFUSAL_RETRIES:
        raise
      logger.warning('%s stopped the reply; sending it again (%d/%d)', model,
                     attempt + 1, REFUSAL_RETRIES)
      if path and os.path.exists(path):
        if before:
          with open(path, 'r+b') as f:
            f.truncate(before)
        else:
          # A refused first message: the session starts again.
          os.remove(path)
  raise AssertionError('unreachable')


def _run_once(prompt: str, model: str, system: str, session: Optional[str],
              resume: bool, cwd: str) -> str:
  cmd = [
      _claude_bin(), '-p', '--output-format', 'json', '--model', model,
      '--tools', '', '--strict-mcp-config', '--setting-sources', '',
      '--disable-slash-commands', '--max-turns', '1'
  ]
  if EFFORT:
    cmd += ['--effort', EFFORT]
  if session and resume:
    cmd += ['--resume', session]
  else:
    cmd += ['--system-prompt', system or 'You are a helpful assistant.']
    cmd += ['--session-id', session
           ] if session else ['--no-session-persistence']
  try:
    proc = sp.run(cmd,
                  input=prompt,
                  capture_output=True,
                  text=True,
                  cwd=cwd,
                  timeout=TIMEOUT,
                  check=False)
  except sp.TimeoutExpired as err:
    raise ClaudeCliError(f'claude -p timed out after {TIMEOUT} s') from err
  try:
    result = json.loads(proc.stdout)
  except json.JSONDecodeError as err:
    raise ClaudeCliError(
        f'claude -p exited {proc.returncode}: '
        f'{proc.stderr.strip() or proc.stdout.strip()}') from err
  global total_cost_usd, total_calls
  cost = result.get('total_cost_usd') or 0
  with _cost_lock:
    total_cost_usd += cost
    total_calls += 1
  # One line per call, so a run's spend is the sum over its log.
  logger.info('claude -p cost: $%.4f (%s, %s turns)', cost, model,
              result.get('num_turns'))
  if result.get('is_error'):
    if 'safeguards flagged' in str(result.get('result')):
      raise ClaudeCliRefusal(f'{model}: {result.get("result")}')
    raise ClaudeCliError(f'claude -p {result.get("subtype")}: '
                         f'{result.get("result")}')
  return result.get('result') or ''


def new_session() -> str:
  return str(uuid.uuid4())


# ================================== ADK ================================== #

_TOOL_PROTOCOL = """
You can call these tools:

{tools}

To call a tool, reply with only this, and nothing after it:
<tool_call>{{"name": "<tool name>", "args": {{<arguments as JSON>}}}}</tool_call>
Call one tool per reply. Its result comes back in a <tool_result> tag.
Only <tool_call> runs anything: other tags in a reply, such as <bash>, are
not executed. Where a tool takes such tags as an argument, put them in that
argument.
"""

_TOOL_CALL = re.compile(r'<tool_call>\s*(\{.*\})\s*</tool_call>', re.DOTALL)


def _declarations(llm_request: LlmRequest) -> list[types.FunctionDeclaration]:
  config = llm_request.config
  if not config or not config.tools:
    return []
  return [d for t in config.tools for d in (t.function_declarations or [])]


def _render_declaration(decl: types.FunctionDeclaration) -> str:
  params = {}
  if decl.parameters and decl.parameters.properties:
    params = {
        k: v.model_dump(exclude_none=True)
        for k, v in decl.parameters.properties.items()
    }
  return (f'- {decl.name}: {(decl.description or "").strip()}\n'
          f'  parameters: {json.dumps(params)}')


def _render_part(part: types.Part) -> str:
  if part.text:
    return part.text
  if part.function_call:
    call = {'name': part.function_call.name, 'args': part.function_call.args}
    return f'<tool_call>{json.dumps(call)}</tool_call>'
  if part.function_response:
    response = part.function_response.response or {}
    body = response.get('result', response)
    return (f'<tool_result name="{part.function_response.name}">\n'
            f'{body}\n</tool_result>')
  return ''


def _transcript(llm_request: LlmRequest) -> str:
  """The whole conversation as one prompt; the CLI call is stateless."""
  turns = []
  for content in llm_request.contents or []:
    who = 'ASSISTANT' if content.role in ('model', 'assistant') else 'USER'
    text = '\n'.join(_render_part(p) for p in content.parts or [])
    turns.append(f'[{who}]\n{text}')
  turns.append('[ASSISTANT]')
  return '\n\n'.join(turns)


def _system(llm_request: LlmRequest) -> str:
  system = ''
  if llm_request.config and llm_request.config.system_instruction:
    system = str(llm_request.config.system_instruction)
  decls = _declarations(llm_request)
  if decls:
    system += _TOOL_PROTOCOL.format(tools='\n'.join(
        _render_declaration(d) for d in decls))
  system += ('\nThe conversation so far is given as [USER] and [ASSISTANT] '
             'turns. Write the next [ASSISTANT] turn only.')
  return system


def _to_response(text: str) -> LlmResponse:
  match = _TOOL_CALL.search(text)
  if match:
    try:
      call = json.loads(match.group(1))
      parts = []
      if text[:match.start()].strip():
        parts.append(types.Part.from_text(text=text[:match.start()].strip()))
      parts.append(
          types.Part.from_function_call(name=call['name'],
                                        args=call.get('args') or {}))
      return LlmResponse(content=types.Content(role='model', parts=parts))
    except (json.JSONDecodeError, KeyError, TypeError):
      logger.warning('Unparsable tool call from Claude: %s', match.group(1))
  return LlmResponse(content=types.Content(
      role='model', parts=[types.Part.from_text(text=text)]))


class ClaudeCliLlm(BaseLlm):
  """An ADK model that runs Claude through `claude -p`."""

  @staticmethod
  def supported_models() -> list[str]:
    return []

  async def generate_content_async(
      self,
      llm_request: LlmRequest,
      stream: bool = False) -> AsyncGenerator[LlmResponse, None]:
    del stream
    prompt, system = _transcript(llm_request), _system(llm_request)
    try:
      text = await asyncio.to_thread(run, prompt, self.model, system)
    except ClaudeCliRefusal:
      fallback = REFUSAL_FALLBACK.get(self.model)
      if not fallback:
        raise
      logger.warning('%s refused the message; asking %s', self.model, fallback)
      text = await asyncio.to_thread(run, prompt, fallback, system)
    yield _to_response(text)
