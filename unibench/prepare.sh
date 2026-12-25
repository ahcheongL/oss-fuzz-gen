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
# A project's Fuzz Introspector report and the webapp's database, once per
# project (as UnitFuzz builds a program's bitcode once):
#
#   unibench/prepare.sh PROJECT
#
# The project is copied into work/oss-fuzz, as
# scripts/run-new-oss-fuzz-project/run-project.sh does. The database covers
# every project prepared so far; a webapp started before it was rebuilt does
# not see the newest one until restarted.

PROJECT=$1
OFG=$(cd "$(dirname "$0")/.." && pwd)
WORK=$OFG/work
OSS_FUZZ_DIR=$WORK/oss-fuzz
FI_DIR=$WORK/fuzz-introspector
PY=$OFG/.venv/bin/python

rm -rf "$OSS_FUZZ_DIR/projects/$PROJECT"
cp -r "$OFG/unibench/projects/$PROJECT" "$OSS_FUZZ_DIR/projects/"

echo "[+] Fuzz Introspector report for $PROJECT"
LOG=$WORK/prepare-$PROJECT.log
(cd "$OSS_FUZZ_DIR" && $PY "$FI_DIR/oss_fuzz_integration/runner.py" \
  introspector "$PROJECT" 1 --disable-webserver) 2>&1 | tee "$LOG"
# runner.py exits 0 when the introspector build fails (ub-jasper: ld.gold on DWARF 5),
# and the report then knows no fuzz target.
if grep -q "Building fuzzers failed" "$LOG"; then
  echo "[-] $PROJECT: the introspector build failed ($LOG)" >&2
  exit 1
fi

echo "[+] Fuzz Introspector database"
(cd "$FI_DIR/tools/web-fuzzing-introspection/app/static/assets/db/" &&
  $PY ./web_db_creator_from_summary.py --local-oss-fuzz "$OSS_FUZZ_DIR")
mkdir -p "$OSS_FUZZ_DIR/venv" "$WORK/prepared"
touch "$WORK/prepared/$PROJECT"
