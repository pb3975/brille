#!/bin/bash
# new.sh FOLDER: makes a repository for an app of your own in a new folder, with Brille in it as a submodule.
#
# The app is the counter, named like the folder. These are the files and the steps of "Your own app" in docs/guide.md,
# and tools/outside_test.sh checks that they are the same. The compiler that is in this clone is linked and not
# downloaded again.
set -euo pipefail
here=$PWD
# shellcheck source=tools/toolchain.sh
source "$(dirname "$0")/toolchain.sh"
cd "${brille:-.}"
home=$PWD
[ $# = 1 ] && [[ $1 != -* ]] || stop "usage: tools/new.sh FOLDER"
cd "$here"
name=$(basename -- "$1")
[[ $name =~ ^[a-z]([a-z0-9_]*[a-z0-9])?$ ]] ||
  stop "The app is named like its folder, and a crate's name has only small letters, digits and _, which isn't the last: $name"
keywords="abstract as async await become box break const continue crate do dyn else enum extern false final fn for gen if impl in
  let loop macro match mod move mut override priv pub ref return self static struct super trait true try type typeof unsafe
  unsized use virtual where while yield"
! grep -qwF -- "$name" <<< "$keywords" || stop "$name is a word of Rust, so take another one."
! grep -qx "$name" <(cd "$home" && sed -nE 's/^ *name = "([^"]*)",$/\1/p' crates/*/BUILD.bazel; printf '%s\n' "${library[@]}" rattle brille harness test) ||
  stop "$name is the name of a crate that the app needs, so take another one."
[ ! -e "$1" ] || stop "$1 is there already."

mkdir -p -- "$1"
cd -- "$1"
folder=$PWD
# Without this, a download that fails would leave a folder that is in the way the next time.
trap 'cd "$here" && rm -rf -- "$folder"' EXIT
git init -q
git submodule --quiet add https://github.com/pb3975/brille.git
# The version that this clone has, unless it is one that nobody else can get.
git -C brille checkout -q "$(git -C "$home" rev-parse HEAD)" 2> /dev/null ||
  echo "This clone of Brille is at a commit that isn't on GitHub, so the app has the newest one from there."
git add brille
if [ -e "$toolchain/bin/rattle" ]; then ln -s "$(realpath "$toolchain")" brille/.toolchain; fi

cp -r brille/examples/counter/src .
sed "s/\"counter\"/\"$name\"/; s/\":counter\"/\":$name\"/" brille/examples/counter/BUILD.bazel > BUILD.bazel
cat > MODULE.bazel <<END
module(name = "$name")

bazel_dep(name = "brille")
local_path_override(
    module_name = "brille",
    path = "brille",
)

bazel_dep(name = "rattle")
local_path_override(
    module_name = "rattle",
    path = "brille/.toolchain/rattle-src/rattle",
)
END
printf '%s\n' brille build > .bazelignore
printf '%s\n' build/ 'bazel-*' > .gitignore

trap - EXIT
echo "The app is in $1. Now, in that folder:"
step() { printf '  %-52s %s\n' "$1" "$2"; }
[ -e brille/.toolchain ] || step "brille/tools/get-rattle.sh" "gets the compiler"
step "brille/tools/build.sh . && build/dev/$name" "builds it with no proofs, and opens its window"
step "brille/tools/get-rattle.sh --proofs" "gets what proving needs"
step "brille/tools/bazel.sh test //..." "proves it, as you should before you ship it"
