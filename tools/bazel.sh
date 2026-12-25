#!/bin/bash
# bazel.sh ARGUMENT...: runs Bazel in the repository that it is called from. Its cache is in Brille's .toolchain, and so
# are options that a ready-made toolchain comes with. Without a .bazelversion there, it takes the version of Brille's.
# `bazel` itself works too.
set -euo pipefail
# shellcheck source=tools/toolchain.sh
source "$(dirname "$0")/toolchain.sh"
[ -e "$toolchain/rattle-src" ] || stop "there is no Rattle in $toolchain/rattle-src. ${brille}tools/get-rattle.sh --proofs gets it, and Bazel"
bazel=$toolchain/bin/bazel; [ -x "$bazel" ] || bazel=bazel
[ -e .bazelversion ] || export USE_BAZEL_VERSION=${USE_BAZEL_VERSION:-$(cat "${brille}.bazelversion")}
options=(--output_user_root="$toolchain/bazel"); [ ! -e "$toolchain/bazelrc" ] || options+=(--bazelrc="$toolchain/bazelrc")
BAZELISK_HOME=${BAZELISK_HOME:-$toolchain/bazelisk} exec "$bazel" "${options[@]}" "${1:-help}" --repo_contents_cache= "${@:2}"
