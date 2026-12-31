#!/bin/bash
# test.sh [CRATE]...: runs the tests of these crates, or of all that have any, with no proofs.
#
# Tests run at the same time, each in a process of its own, since a panic ends the process. The crates are in the
# repository that this is called from. A folder in it with a MODULE.bazel is another one, such as Brille as a submodule.
set -euo pipefail
# shellcheck source=tools/toolchain.sh
source "$(dirname "$0")/toolchain.sh"
IFS=$'\n'
[ $# -gt 0 ] || set -- $(find . -mindepth 1 -type d \( -name '.*' -o -path ./build -o -exec test -e {}/MODULE.bazel \; \) -prune \
  -o -path '*/src/*.rt' -exec grep -l '^ *#\[test\]' {} + | sed -E 's|^\./||; s,(^|/)src/.*,,; s|^$|.|' | sort -u)
[ $# -gt 0 ] || stop "no crate in $PWD has a test"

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
  crate=$(no_option "${crate%/}")
  program=$("${brille}tools/build.sh" --tests "$crate" | tail -1)
  results=$(xargs -r -P "$(nproc)" -L 1 bash -c 'one "$0" "$1" "$2"' "$program" < "$program.list" | sort -z | tr '\0' '\n')
  grep -v '^ok' <<< "$results" || true
  echo "$crate: $(grep -c '^ok' <<< "$results" || true) passed, $(grep -c '^FAILED' <<< "$results" || true) failed"
  ! grep -q '^FAILED' <<< "$results" || failed=1
done
echo "No proof was checked. ${brille}tools/bazel.sh test //... does that, and refuses some code that runs here." >&2
exit $failed
