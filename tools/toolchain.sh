# shellcheck shell=bash disable=SC2034
# Where the compiler and the standard library are. Every script here sources this.
#
# RATTLE is the compiler, and RATTLE_LIBRARY a folder with what `bazel build` makes of each library crate, such as
# std.rti. `tools/library.sh` fills it.
RATTLE=${RATTLE:-$PWD/.toolchain/bin/rattle}
RATTLE_LIBRARY=${RATTLE_LIBRARY:-$PWD/.toolchain/library}
library=(core os access heap global alloc std)
library_names=core,os,access,heap,global,alloc,std

crate_name() { sed -nE 's/^ *name = "([^"]*)",?$/\1/p' "$1/BUILD.bazel" | head -1; }
crate_root() { if [ -e "$1/src/lib.rt" ]; then echo "$1/src/lib.rt"; else echo "$1/src/main.rt"; fi; }
crate_deps() { sed -nE 's|^ *"//([^":]*)(:[^"]*)?",?$|\1|p' "$1/BUILD.bazel"; }
