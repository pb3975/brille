#!/bin/bash
# outside_test.sh [--proofs]: makes an app in an empty folder, as "Your own app" in docs/guide.md says, and builds and
# tests it there.
#
# The files and the commands are the guide's, word for word. Only Brille comes from the last commit here and not from
# GitHub, Rattle from this .toolchain, and the app prints what its window would show. With --proofs, Bazel proves it too,
# which takes some minutes, since nothing from before counts in a new folder.
set -euo pipefail
# shellcheck source=tools/toolchain.sh
source "$(dirname "$0")/toolchain.sh"
cd "${brille:-.}"
home=$PWD shows='button "Add one"'
git diff --quiet HEAD || echo "This tests the last commit, without what you changed since."

# block WORDS [FILE]: the block in the guide, or in this file, below the first line with these words.
block() {
  awk -v words="$1" '!found { found = index($0, words); next } /^```/ { if (++fences == 2) exit; next } fences' \
    "$home/${2:-docs/guide.md}"
}

cmp <(block '`BUILD.bazel` names') examples/counter/BUILD.bazel
cmp <(block '## An app' README.md) <(sed '/^#\[cfg(test)\]/,$d' examples/counter/src/main.rt | sed '$d')

work=$(mktemp -d) proving=
clean_up() {
  cd "$work"
  # What Bazel made is in .toolchain, and its server goes on until it is told to stop.
  [ -z "$proving" ] || brille/tools/bazel.sh clean --expunge 2> /dev/null || true
  rm -rf "$work"
}
trap clean_up EXIT
cd "$work"
export GIT_CONFIG_COUNT=2 GIT_CONFIG_KEY_0=protocol.file.allow GIT_CONFIG_VALUE_0=always
export GIT_CONFIG_KEY_1=url.file://$home.insteadOf GIT_CONFIG_VALUE_1=https://github.com/pb3975/brille.git
eval "$(block 'By hand, in a new folder')"
ln -s "$toolchain" brille/.toolchain
for file in BUILD.bazel MODULE.bazel .bazelignore .gitignore; do
  block "\`$file\` " > $file
  [ -s $file ] || stop "docs/guide.md has no $file"
done

# The command that makes all of this gives the same.
mkdir made
"$home/tools/new.sh" made/counter > message
for file in BUILD.bazel MODULE.bazel .bazelignore .gitignore src .gitmodules; do diff -r $file made/counter/$file; done
[ "$(git -C made/counter/brille rev-parse HEAD)" = "$(git -C "$home" rev-parse HEAD)" ] || stop "tools/new.sh takes another version of Brille"
git -C made/counter diff --quiet --ignore-submodules=dirty || stop "git has another version of Brille than tools/new.sh takes"
"$home/tools/new.sh" made/other >> message
(cd made/other && brille/tools/build.sh . && build/dev/other --tree) | grep -F "$shows" || stop "the app that tools/new.sh makes doesn't show: $shows"
for wrong in made/counter made/brille_kit made/std made/Upper made/with-dash made/ends_ made/match made/rattle --help; do
  ! "$home/tools/new.sh" "$wrong" 2>> message || stop "tools/new.sh takes $wrong"
done
! GIT_CONFIG_KEY_1=url.file:///nowhere.insteadOf "$home/tools/new.sh" made/late 2>> message || stop "tools/new.sh needs no Brille"
[ ! -e made/late ] || stop "tools/new.sh leaves a folder behind if it can't get Brille"
rm -rf made

# No window opens with --tree.
commands=$(block 'These are the commands' | sed -E 's, (build/dev|bazel-bin)/counter|^bazel-bin/counter,& --tree,')
if [ "${1:-}" = --proofs ]; then proving=yes; else commands=$(grep -v bazel <<< "$commands"); fi
eval "$commands" | tee output
[ "$(grep -c "$shows" output)" = "$(grep -c -- --tree <<< "$commands")" ] || stop "the window doesn't show: $shows"
grep -qx '\.: 1 passed, 0 failed' output || stop "the test didn't run"
! git status --porcelain | grep -E 'build/|bazel-' || stop "git would keep what was built"

# A second crate, which the app uses.
mkdir -p shared/src
sed 's/rattle_binary/rattle_library/; s/counter/shared/; /o3 = /d; /@brille/d' BUILD.bazel > shared/BUILD.bazel
printf '%s\n' '#![dialect(Rust)]' 'pub fn one() -> i64 { 1 }' '#[test]' 'fn is_one() { assert_eq!(one(), 1); }' > shared/src/lib.rt
sed -i 's|^    deps = \[|&\n        "//shared",|' BUILD.bazel
sed -i 's/s.count += 1/s.count += shared::one()/' src/main.rt
brille/tools/test.sh | tee output
[ "$(grep -c ': 1 passed, 0 failed' output)" = 2 ] || stop "the tests of two crates didn't run"
[ -z "$proving" ] || brille/tools/bazel.sh test //...

# refuses CHANGE WORDS: with this change to its BUILD.bazel, the app isn't built, and the message has these words.
mkdir twin
refuses() {
  sed "$1" BUILD.bazel > twin/BUILD.bazel
  ! brille/tools/build.sh twin 2> message || stop "this was built: $1"
  grep -F "$2" message || stop "the message doesn't say '$2': $(cat message)"
}
refuses 's/"counter"/"brille_kit"/' 'are both crates named brille_kit'
refuses 's/"counter"/"twin"/; s/kit:brille_kit/kit/' 'needs "@brille//crates/kit", but the crate there is "@brille//crates/kit:brille_kit"'
refuses 's/"counter"/"twin"/; s/kit:/kitt:/' 'twin/BUILD.bazel needs "@brille//crates/kitt:brille_kit", but there is no'
refuses 's/"counter"/"twin"/; s|//shared|//:counter|' 'needs "//:counter", but that is a rattle_binary'
echo "What docs/guide.md says works."
