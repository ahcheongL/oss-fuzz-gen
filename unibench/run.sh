#!/bin/bash -eu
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
#
# Arm L of UnitFuzz's evaluation: OSS-Fuzz-gen's agent pipeline on the
# functions a UnitFuzz analysis selected, for one unibench program.
#
#   unibench/run.sh PROJECT ANALYSIS [run_all_experiments.py options]
#   unibench/run.sh ub-jhead /ssd_home/.../runs/sonnet3h-1106b/jhead_jhead
#
# As scripts/run-new-oss-fuzz-project/run-project.sh does: the project is
# copied into work/oss-fuzz, Fuzz Introspector runs on it locally and serves
# its report, and OSS-Fuzz-gen asks that instance, so every piece of context is
# from the release unibench builds. The model is Claude through `claude -p`;
# the token comes from ~/.config/ofg_acl.env (CLAUDE_CODE_OAUTH_TOKEN).

PROJECT=$1
ANALYSIS=$2
shift 2

OFG=$(cd "$(dirname "$0")/.." && pwd)
WORK=$OFG/work
OSS_FUZZ_DIR=$WORK/oss-fuzz
FI_DIR=$WORK/fuzz-introspector
MODEL=${MODEL:-claude-code-sonnet}
OUT=$OFG/results/$PROJECT
PY=$OFG/.venv/bin/python

set -a
. ~/.config/ofg_acl.env
set +a

rm -rf "$OSS_FUZZ_DIR/projects/$PROJECT"
cp -r "$OFG/unibench/projects/$PROJECT" "$OSS_FUZZ_DIR/projects/"

echo "[+] Fuzz Introspector report for $PROJECT"
(cd "$OSS_FUZZ_DIR" && $PY "$FI_DIR/oss_fuzz_integration/runner.py" \
  introspector "$PROJECT" 1 --disable-webserver)

echo "[+] Fuzz Introspector webapp"
curl --silent http://localhost:8080/api/shutdown || true
(cd "$FI_DIR/tools/web-fuzzing-introspection/app/static/assets/db/" &&
  $PY ./web_db_creator_from_summary.py --local-oss-fuzz "$OSS_FUZZ_DIR")
(cd "$FI_DIR/tools/web-fuzzing-introspection/app/" &&
  FUZZ_INTROSPECTOR_LOCAL_OSS_FUZZ=$OSS_FUZZ_DIR $PY ./main.py >> /dev/null 2>&1 &)
until curl --silent 127.0.0.1:8080 | grep -q Fuzzing; do sleep 5; done
trap 'curl --silent http://localhost:8080/api/shutdown || true' EXIT

echo "[+] Benchmark from $ANALYSIS"
mkdir -p "$OUT"
$PY "$OFG/unibench/make_benchmark.py" "$PROJECT" "$ANALYSIS" \
  -o "$OUT/benchmark.yaml" -of "$OSS_FUZZ_DIR"

echo "[+] OSS-Fuzz-gen, $MODEL"
# Keep work/oss-fuzz as it is (run-project.sh does the same).
export OFG_CLEAN_UP_OSS_FUZZ=0
mkdir -p "$OSS_FUZZ_DIR/venv"
cd "$OFG"
$PY ./run_all_experiments.py \
  --model="$MODEL" \
  --agent \
  --custom-pipeline=harness_repair \
  -y "$OUT/benchmark.yaml" \
  -of "$OSS_FUZZ_DIR" \
  -e http://127.0.0.1:8080/api \
  -w "$OUT/work" "$@"
