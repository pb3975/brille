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

# Whether a crate's first rule makes a program, which no other crate can use.
is_program() { [[ $(grep -m 1 -E '^rattle_(binary|library)\(' "$1/BUILD.bazel") == rattle_binary* ]]; }

# The labels of what a crate depends on, as its BUILD.bazel has them.
crate_labels() { sed -nE 's|^ *"((@brille)?//[^"]*)",?$|\1|p' "$1/BUILD.bazel"; }

# label_folder CRATE LABEL: the folder. `//x` is in the crate's own repository, and `@brille//x` in Brille.
label_folder() {
  local folder=${2#*//}
  folder=${folder%%:*}
  if [[ $2 == @* || ( -n $brille && $1/ == "$brille"* ) ]]; then folder=$brille$folder; fi
  no_option "${folder:-.}"
}

crate_deps() { local label; crate_labels "$1" | while read -r label; do label_folder "$1" "$label"; done; }
