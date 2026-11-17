# OSS-Fuzz-gen on unibench programs

Arm L of UnitFuzz's evaluation (`UnitFuzz/docs/BASELINES.md`): OSS-Fuzz-gen's agent pipeline,
on Claude, writes a harness for each function a UnitFuzz analysis selected.

    unibench/run.sh ub-jhead     <analysis>/jhead_jhead
    unibench/run.sh ub-liblouis  <analysis>/liblouis_lou_checktable

`<analysis>` is a UnitFuzz analysis (`orchestrator.py -o`). Its `state.json` lists the
functions, and `make_benchmark.py` turns them into the benchmark YAML. Results go to
`results/<project>/`.

## Setup, once

    python3.12 -m venv .venv && .venv/bin/pip install -r requirements.txt
    mkdir work && cd work
    git clone --depth 1 https://github.com/google/oss-fuzz
    git clone --depth 1 https://github.com/ossf/fuzz-introspector
    cd .. && .venv/bin/pip install -r work/fuzz-introspector/tools/web-fuzzing-introspection/requirements.txt
    .venv/bin/pip install click==8.1.8      # the webapp pins 8.1.3; google-adk needs >= 8.1.8

Two more things are needed:

- Docker: OSS-Fuzz builds and runs everything in containers.
- `~/.config/ofg_acl.env` holding `CLAUDE_CODE_OAUTH_TOKEN` (from `claude setup-token`), with
  `claude` on `PATH`.

## Projects

`projects/ub-<project>` are OSS-Fuzz projects pinned to the releases unibench builds:

| project | release | source | fuzz target |
|---|---|---|---|
| `ub-jhead` | 3.04 | Debian's orig tarball, sha256-checked | `jhead_fuzzer`: `ReadJpegFile(READ_METADATA)` on the input |
| `ub-liblouis` | 3.3.0 | tag `v3.3.0` (commit checked) | `lou_table_fuzzer`: `lou_checkTable` on the input |

These releases ship no fuzzers, and OSS-Fuzz-gen needs one target per project to write
into. Each project's one target does what the unibench program does on its input.

- **jhead** is a program: its sources are built with `-Dmain=jhead_main` into
  `libjhead.a`. `ErrFatal` calls `exit`, so truncated JPEGs end the fuzzer ("fuzz target
  exited"), as they end `jhead`.
- **liblouis**'s tables are installed under `$OUT/liblouis`. The compiled-in table directory
  then resolves `include`s, as the installed `lou_checktable` does. Without them, 3.3.0
  loops on a missing included table (the seed `marburg`).

## Changes to OSS-Fuzz-gen

- `llm_toolkit/claude_cli.py`, `llm_toolkit/models.py` (`claude-code-sonnet`,
  `claude-code-opus`), `agent/base_agent.py`: Claude through `claude -p`, for the chat
  agents and the ADK agents (ContextAnalyzer).
- `tool/container_tool.py`: the agents' command container runs with `--network=none`, so
  their commands cannot fetch later sources, fixes or PoCs.
