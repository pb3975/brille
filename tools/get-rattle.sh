#!/bin/bash
# get-rattle.sh [--proofs]: gets the compiler and the standard library that Brille is made with, into .toolchain.
#
# Without --proofs that is all that tools/build.sh and tools/test.sh need. With it, this also gets what proving needs:
# Rattle's source, the results of checking the proofs of its library, which take a long time and much memory to check
# again, and Bazelisk, which gets the right Bazel. .toolchain/bazelrc has Bazel take those results. With
# --define checked=off it checks these proofs too.
#
# Rattle has no official builds. tools/pack-rattle.sh made these two files from its source, and README.md says how to
# do that yourself. A file with a single other byte is refused.
#
# An app that has Brille as a submodule calls brille/tools/get-rattle.sh, and all of it goes into brille/.toolchain.
#
# BRILLE_RELEASE is another place to get the files from, such as file:///some/folder. While the repository is private,
# GH_TOKEN has to be a token that can read it, as in: GH_TOKEN=$(gh auth token) tools/get-rattle.sh
set -euo pipefail
# shellcheck source=tools/toolchain.sh
source "$(dirname "$0")/toolchain.sh"

commit=3237c1496bb7566637d2bacf51c67d8c984d4e56
compiler_sum=f33002fbf311d44a0c1d4df229dbcbed5bdb06e401a992fb12f615fdc35747e0
toolchain_sum=1e632aa1d49314ba0f48627fc7d91aba692dadb69f237ca28c06f7c9adada969
checked_sum=18fb429a8c2dc368ee4a9cd3781f41a18719eca9a63273cb914431067ffd0364
bazelisk=https://github.com/bazelbuild/bazelisk/releases/download/v1.31.0/bazelisk-linux-amd64
bazelisk_sum=37c6c243a5a0d2cb6a16a74012c108c47ae9eb5c0455251881e66e7f393a4ce1
repository=pb3975/brille tag=rattle-${commit::8}
release=${BRILLE_RELEASE:-https://github.com/$repository/releases/download/$tag}

proofs=
case ${1:-} in
  '') ;;
  --proofs) proofs=yes ;;
  *) echo "usage: tools/get-rattle.sh [--proofs]" >&2; exit 2 ;;
esac

[ "$(uname -sm)" = "Linux x86_64" ] || stop "Rattle runs on x86-64 Linux only."
grep -qw avx2 /proc/cpuinfo || stop "Rattle needs a processor with AVX2, and this one has none."
for tool in curl tar zstd sha256sum ${proofs:+git gcc}; do
  [ -n "$(type -P $tool)" ] || stop "This needs $tool. Please install it first."
done

to=$toolchain
mkdir -p "$to/bin"
work=$(mktemp -d "$to/get.XXXX")
trap 'rm -rf "$work"' EXIT

has() { [ -e "$1" ] && echo "$2  $1" | sha256sum --check --status; }

# download ADDRESS SUM CURL-OPTION...: puts it in $work/file.
download() {
  curl -fL --retry 3 --progress-bar -o "$work/file" "${@:3}" "$1" || stop "Could not get $1"
  has "$work/file" "$2" || stop "$1 isn't the file that it should be. Nothing was changed."
}

# from_release NAME SUM. The files of a private repository have addresses that only GitHub's API tells.
from_release() {
  echo "Getting $1"
  if [ -z "${GH_TOKEN:-}" ] || curl -fsIL -o /dev/null "$release/$1"; then
    download "$release/$1" "$2"
    return
  fi
  local assets address
  # The token goes through a pipe, so that no other user sees it in the list of processes.
  token() { echo "header = \"Authorization: Bearer $GH_TOKEN\""; }
  assets=$(curl -fsSL --retry 3 --config <(token) "https://api.github.com/repos/$repository/releases/tags/$tag") ||
    stop "GH_TOKEN can't read the release $tag of $repository"
  address=$(python3 -c 'import json, sys; print(*[a["url"] for a in json.load(sys.stdin)["assets"] if a["name"] == sys.argv[1]])' \
    "$1" <<< "$assets")
  [ -n "$address" ] || stop "The release $tag of $repository has no $1"
  download "$address" "$2" --config <(token; echo 'header = "Accept: application/octet-stream"')
}

if [ -e "$to/bin/rattle" ]; then
  has "$to/bin/rattle" $compiler_sum || stop "$to/bin/rattle is another compiler. Move .toolchain away first."
fi
if [ ! -e "$to/bin/rattle" ] || [ ! -e "$to/library/std.rti" ]; then
  from_release "$tag-x86_64.tar.zst" $toolchain_sum
  mkdir -p "$work/new" "$to/library"
  tar --zstd -xf "$work/file" -C "$work/new"
  mv "$work"/new/lib/*/* "$to/library/"
  rm -rf "$to/licenses" && mkdir "$to/licenses"
  mv "$work"/new/{LICENSE,NOTICE,notices} "$to/licenses/"
  # Last, since a compiler in its place says that all of this is there.
  mv "$work/new/bin/rattle" "$to/bin/"
fi
echo "The compiler is ${brille}.toolchain/bin/rattle, and its library is in ${brille}.toolchain/library."
if [ -z "$proofs" ]; then
  [ -n "$brille" ] || echo "Now build the gallery and start it: tools/build.sh examples/gallery && build/dev/gallery"
  exit
fi

source=$to/rattle-src
if [ ! -e "$source" ]; then
  echo "Getting the source of Rattle, about 150 MB"
  git init -q "$work/source"
  git -C "$work/source" fetch --depth 1 https://github.com/anthropics/rattle $commit
  git -C "$work/source" checkout -q FETCH_HEAD
  mv "$work/source" "$source"
fi
[ "$(git -C "$source" rev-parse HEAD)" = $commit ] || stop "$source is another version of Rattle. Move it away first."
[ -e "$source/rattle/build/rattle" ] || install -D "$to/bin/rattle" "$source/rattle/build/rattle"
has "$source/rattle/build/rattle" $compiler_sum || stop "$source/rattle/build/rattle is another compiler. Move it away first."
if [ ! -e "$source/rattle/build/checked" ]; then
  from_release "$tag-checked.tar.zst" $checked_sum
  mkdir "$work/checked"
  tar --zstd -xf "$work/file" -C "$work/checked"
  mv "$work/checked/checked" "$source/rattle/build/"
fi
echo "build --define checked=take" > "$to/bazelrc"

if [ ! -e "$to/bin/bazel" ]; then
  echo "Getting Bazelisk"
  download $bazelisk $bazelisk_sum
  install "$work/file" "$to/bin/bazel"
fi
echo "Now prove what is here: ${brille}tools/bazel.sh test //..."
