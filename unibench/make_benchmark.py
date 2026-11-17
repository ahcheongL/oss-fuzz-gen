#!/usr/bin/env python3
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
"""Writes a benchmark YAML for the functions a UnitFuzz analysis selected.

    unibench/make_benchmark.py PROJECT ANALYSIS -o OUT.yaml [-e ENDPOINT]

ANALYSIS is a UnitFuzz analysis directory (its state.json lists the selected
functions, in selection order). Signatures, parameters and the project's fuzz
target come from the Fuzz Introspector instance at ENDPOINT, built for PROJECT
by unibench/run.sh. Functions the introspector does not know are reported and
left out.
"""

import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# pylint: disable=wrong-import-position,protected-access
from data_prep import introspector
from experiment import benchmark as benchmarklib
from experiment import oss_fuzz_checkout


def selected_functions(analysis: str) -> list[str]:
  with open(os.path.join(analysis, 'state.json')) as f:
    state = json.load(f)
  return list(state['functions'])


def main() -> int:
  ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
  ap.add_argument('project')
  ap.add_argument('analysis')
  ap.add_argument('-o', '--out', required=True)
  ap.add_argument('-e',
                  '--endpoint',
                  default='http://127.0.0.1:8080/api',
                  help='the local Fuzz Introspector API')
  ap.add_argument('-of',
                  '--oss-fuzz-dir',
                  default=os.path.join(
                      os.path.dirname(os.path.dirname(
                          os.path.abspath(__file__))), 'work', 'oss-fuzz'))
  args = ap.parse_args()

  introspector.set_introspector_endpoints(args.endpoint)
  oss_fuzz_checkout.OSS_FUZZ_DIR = args.oss_fuzz_dir
  language = oss_fuzz_checkout.get_project_language(args.project)
  harness, target_name, _ = introspector._get_harness_intrinsics(
      args.project, [], language)
  if not harness:
    print(f'{args.project}: the introspector knows no fuzz target',
          file=sys.stderr)
    return 1

  benchmarks, missing = [], []
  for name in selected_functions(args.analysis):
    function = introspector.query_introspector_target_function(
        args.project, name)
    if not function:
      missing.append(name)
      continue
    benchmarks.append(
        benchmarklib.Benchmark(
            benchmark_id='cli',
            project=args.project,
            language=language,
            function_signature=function.get('function_signature', ''),
            function_name=introspector.get_raw_function_name(
                function, args.project),
            return_type=introspector._get_clean_return_type(
                function, args.project),
            params=introspector._group_function_params(
                introspector._get_clean_arg_types(function, args.project),
                introspector._get_arg_names(function, args.project, language),
                language),
            target_path=harness,
            preferred_target_name=target_name,
            function_dict=function))

  if not benchmarks:
    print(f'{args.project}: none of the functions is known', file=sys.stderr)
    return 1
  out_dir, out_name = os.path.split(os.path.abspath(args.out))
  benchmarklib.Benchmark.to_yaml(benchmarks,
                                 outdir=out_dir,
                                 out_basename=out_name)
  print(f'{args.out}: {len(benchmarks)} functions; '
        f'not in the introspector: {", ".join(missing) or "none"}')
  return 0


if __name__ == '__main__':
  sys.exit(main())
