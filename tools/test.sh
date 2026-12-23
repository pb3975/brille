#!/bin/bash
# test.sh [CRATE]...: runs the tests of these crates, or of all that have any, with no proofs.
#
# Tests run at the same time, each in a process of its own, since a panic ends the process.
set -euo pipefail
cd "$(dirname "$0")/.."
source tools/toolchain.sh
[ $# -gt 0 ] || set -- $(grep -rl --include='*.rt' '^ *#\[test\]' crates examples apps 2>/dev/null | cut -d/ -f1,2 | sort -u)

# Each result ends in a zero byte, so that sorting keeps a test's output below its name.
one() {
  local status=0 output
  output=$(timeout 60 "$1" "$2" 2>&1) || status=$?
  if [ $status = 0 ]; then
    printf 'ok      %s\0' "$3"
  else
    printf 'FAILED  %s (status %s)\n%s\0' "$3" $status "$(sed 's/^/        /' <<< "$output" | head -12)"
  fi
}
export -f one

failed=0
for crate; do
  crate=${crate%/}
  program=$(tools/build.sh --tests "$crate" | tail -1)
  results=$(xargs -r -P "$(nproc)" -L 1 bash -c 'one "$0" "$1" "$2"' "$program" < "$program.list" | sort -z | tr '\0' '\n')
  grep -v '^ok' <<< "$results" || true
  echo "$crate: $(grep -c '^ok' <<< "$results" || true) passed, $(grep -c '^FAILED' <<< "$results" || true) failed"
  ! grep -q '^FAILED' <<< "$results" || failed=1
done
exit $failed
