#!/bin/sh
# PaperDesk — full test run. Everything must be green before packaging.
set -e
cd "$(dirname "$0")"
node tools/build-css.js
node tests/regress.js
node tests/ui.js
node tests/probe.js
node tests/tape.js
# The 764 assertions from 1.17.0 — the strongest regression net this project
# has. They were outside the package (and outside this script) until 1.20.0.
sh tests-1.17.0/run.sh
printf 'SAFETY audit (must print nothing): '
if grep -rEn "oms/orders|place_order|/orders\b" src/ popup/; then
  echo "FAILED — real order endpoint referenced"; exit 1
else
  echo "clean"
fi
