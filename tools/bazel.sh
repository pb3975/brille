#!/bin/bash
# bazel.sh ARGUMENT...: runs Bazel with this folder's own cache. `bazel` itself works too.
cd "$(dirname "$0")/.." || exit
here=$PWD/.toolchain
[ -e "$here/rattle-src" ] || { echo "there is no Rattle in .toolchain/rattle-src. tools/get-rattle.sh --proofs gets it, and Bazel" >&2; exit 1; }
bazel=$here/bin/bazel; [ -x "$bazel" ] || bazel=bazel
BAZELISK_HOME=${BAZELISK_HOME:-$here/bazelisk} exec "$bazel" --output_user_root="$here/bazel" "$1" --repo_contents_cache= "${@:2}"
