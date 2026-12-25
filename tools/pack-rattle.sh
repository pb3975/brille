#!/bin/bash
# pack-rattle.sh: makes the two files that tools/get-rattle.sh gets, once for each version of Rattle, in build/release.
#
# .toolchain/rattle-src has to be a clone of Rattle in which rattle/bootstrap.sh has made the compiler, and
# rattle/bootstrap/notices.sh has then collected the licenses of all that is in it. This checks the proofs of Rattle's
# library, and packs the results in the way that Rattle's own rules offer (rattle/bazel/checked.bzl).
#
# Put both files in a release named rattle-COMMIT, and the commit and the sums in tools/get-rattle.sh.
set -euo pipefail
# shellcheck source=tools/toolchain.sh
source "$(dirname "$0")/toolchain.sh"
cd "${brille:-.}"
from=$PWD/.toolchain/rattle-src/rattle out=$PWD/build/release
name=rattle-$(git -C "$from" rev-parse HEAD | cut -c1-8)
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
mkdir -p "$out" "$work"/{checked,toolchain/{bin,lib}}
[ -d "$from/build/notices" ] || stop "run rattle/bootstrap/notices.sh in Rattle's folder first"

# Any program needs all of the library.
tools/bazel.sh build --disk_cache= --define checked=record //examples/hello
find -L bazel-bin/external/rattle+ -path '*.record/*.tar' -exec cp -t "$work/checked" {} +
# Contracts, theorem, typing and the theorem with its tests of each crate, and the two parts of the logic.
[ "$(find "$work/checked" -type f | wc -l)" = $((4 * ${#library[@]} + 2)) ] || stop "some results are missing"

tools/bazel.sh build --output_groups=code "${library[@]/#/@rattle//library/}"
for crate in "${library[@]}"; do
  mkdir "$work/toolchain/lib/$crate"
  cp -L "bazel-bin/external/rattle+/library/$crate/$crate".{rti,rtc,rtb,rtg,rts} "$work/toolchain/lib/$crate/"
done
cp "$from/build/rattle" "$work/toolchain/bin/"
cp "$from/../LICENSE" "$from/NOTICE" "$work/toolchain/"
cp -R "$from/build/notices" "$work/toolchain/"
cp -R "$from/build/notices" "$work/checked/"

pack() { # NAME FOLDER WHAT...
  tar --sort=name --mtime=@0 --owner=0 --group=0 --numeric-owner --mode=u=rwX,go=rX -C "$2" -cf - "${@:3}" |
    zstd -q -f -T0 -12 --long=27 -o "$out/$name-$1.tar.zst"
}
pack x86_64 "$work/toolchain" LICENSE NOTICE bin lib notices
pack checked "$work" checked
cd "$out" && sha256sum "$name"-{x86_64,checked}.tar.zst
