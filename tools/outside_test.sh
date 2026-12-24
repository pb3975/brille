#!/bin/bash
# outside_test.sh [--proofs]: makes an app in an empty folder, as "Your own app" in README.md says, and builds and tests
# it there.
#
# The files and the commands are the README's, word for word. Only Brille comes from the last commit here and not from
# GitHub, Rattle from this .toolchain, and the app prints what its window would show. With --proofs, Bazel proves it too,
# which takes some minutes, since nothing from before counts in a new folder.
set -euo pipefail
# shellcheck source=tools/toolchain.sh
source "$(dirname "$0")/toolchain.sh"
cd "${brille:-.}"
home=$PWD shows='button "Add one"'
git diff --quiet HEAD || echo "This tests the last commit, without what you changed since."

# The block in README.md below the first line with these words.
block() { awk -v words="$1" '!found { found = index($0, words); next } /^```/ { if (++fences == 2) exit; next } fences' "$home/README.md"; }

cmp <(block '`BUILD.bazel` names') examples/counter/BUILD.bazel
cmp <(block '## An app') <(sed '/^#\[cfg(test)\]/,$d' examples/counter/src/main.rt | sed '$d')

work=$(mktemp -d)
trap 'cd "$work"; [ ! -e bazel-out ] || brille/tools/bazel.sh clean --expunge 2> /dev/null; rm -rf "$work"' EXIT
cd "$work"
export GIT_CONFIG_COUNT=2 GIT_CONFIG_KEY_0=protocol.file.allow GIT_CONFIG_VALUE_0=always
export GIT_CONFIG_KEY_1=url.file://$home.insteadOf GIT_CONFIG_VALUE_1=https://github.com/pb3975/brille.git
eval "$(block 'In a new folder')"
ln -s "$toolchain" brille/.toolchain
for file in BUILD.bazel MODULE.bazel .bazelignore .gitignore; do
  block "\`$file\` " > $file
  [ -s $file ] || stop "README.md has no $file"
done

# No window opens with --tree.
commands=$(block 'These are the commands' | sed -E 's, (build/dev|bazel-bin)/counter|^bazel-bin/counter,& --tree,')
[ "${1:-}" = --proofs ] || commands=$(grep -v bazel <<< "$commands")
eval "$commands" | tee output
[ "$(grep -c "$shows" output)" = "$(grep -c -- --tree <<< "$commands")" ] || stop "the window doesn't show: $shows"
grep -qx '\.: 1 passed, 0 failed' output || stop "the test didn't run"
! git status --porcelain | grep -E 'build/|bazel-' || stop "git would keep what was built"

mkdir twin
sed 's/"counter"/"brille_kit"/' BUILD.bazel > twin/BUILD.bazel
! brille/tools/build.sh twin 2> message || stop "two crates of the same name were built"
grep 'are both crates named brille_kit' message || stop "no clear message about two crates of the same name: $(cat message)"
echo "What README.md says works."
