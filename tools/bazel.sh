#!/bin/bash
# bazel.sh ARGUMENT...: runs Bazel with this folder's own cache. `bazel` itself works too.
#
# Rattle's scripts need GNU's coreutils. Where the system has others, .toolchain/gnubin links to GNU's.
cd "$(dirname "$0")/.."
here=$PWD/.toolchain
bazel=$here/bin/bazel; [ -x "$bazel" ] || bazel=bazel
[ ! -d "$here/gnubin" ] || PATH=$here/gnubin:$PATH
BAZELISK_HOME=${BAZELISK_HOME:-$here/bazelisk} exec "$bazel" --output_user_root="$here/bazel" "$1" --repo_contents_cache= "${@:2}"
