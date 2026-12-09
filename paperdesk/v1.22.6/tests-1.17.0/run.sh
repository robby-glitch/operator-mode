#!/bin/sh
# The 1.17.0 suites — 11 files. Every one must end green.
#
# `tail -1` used to be the summary line; each suite now prints a blank line
# after it, so this script printed eleven blank names and a CRASH looked exactly
# like a pass. Pick the summary line out by name, and fail the whole run if any
# suite exits non-zero or prints no summary at all.
d="$(dirname "$0")"
bad=0
for t in run ws features bands flow chart chain replay hold auto ui; do
  out=$(node "$d/$t.js" 2>&1)
  rc=$?
  line=$(printf '%s\n' "$out" | grep -E '[0-9]+ passed' | tail -1)
  printf '%-9s %s\n' "$t" "${line:-NO SUMMARY — suite crashed}"
  if [ $rc -ne 0 ] || [ -z "$line" ]; then
    bad=1
    printf '%s\n' "$out" | tail -20
  fi
done
if [ $bad -ne 0 ]; then echo "1.17.0 suites: FAILED"; exit 1; fi
echo "1.17.0 suites: all green"
