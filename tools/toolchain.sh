# shellcheck shell=bash disable=SC2034
# Where things are. Every script here sources this, and so works in the repository that it was called from.
#
# That is the nearest folder upward with a MODULE.bazel, or else the current one. `brille` leads from there to Brille's
# own folder: it is empty in Brille itself, and such as `brille/` in a repository that has Brille as a submodule.
#
# RATTLE is the compiler, and RATTLE_LIBRARY a folder with what `bazel build` makes of each library crate, such as
# std.rti. `tools/library.sh` fills it. Whoever calls, both are in Brille's .toolchain.
unset CDPATH  # With it, `cd` can go elsewhere, and prints where it went.
brille=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
toolchain=$brille/.toolchain
RATTLE=${RATTLE:-$toolchain/bin/rattle}
RATTLE_LIBRARY=${RATTLE_LIBRARY:-$toolchain/library}
library=(core os access heap global alloc std)
library_names=core,os,access,heap,global,alloc,std

root=$PWD
until [ -e "$root/MODULE.bazel" ] || [ -z "$root" ]; do root=${root%/*}; done
cd "${root:-.}" || exit
if [ . -ef "$brille" ]; then brille=; else brille=$(realpath --relative-to=. "$brille")/; fi

stop() { echo "$@" >&2; exit 1; }

# A folder, written so that no command takes it for an option.
no_option() { if [[ $1 == -* ]]; then echo "./$1"; else echo "$1"; fi; }

crate_name() { sed -nE 's/^ *name = "([^"]*)",?$/\1/p' "$1/BUILD.bazel" | head -1; }
crate_root() { if [ -e "$1/src/lib.rt" ]; then echo "$1/src/lib.rt"; else echo "$1/src/main.rt"; fi; }

# The folders of what a crate depends on. `//x` is in the crate's own repository, and `@brille//x` in Brille.
crate_deps() {
  local label own=
  [[ -z $brille || $1/ != "$brille"* ]] || own=$brille
  sed -nE 's|^ *"((@brille)?//[^":]*)(:[^"]*)?",?$|\1|p' "$1/BUILD.bazel" | while read -r label; do
    if [[ $label == @* ]]; then label=$brille${label#*//}; else label=$own${label#*//}; fi
    no_option "${label:-.}"
  done
}
