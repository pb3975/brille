#!/bin/bash
# package.sh: packs the proved gallery, monitor and apps, with the licenses of all that is in them, in build/release.
#
# It has Bazel prove what isn't proved yet, so it needs what `tools/get-rattle.sh --proofs` gets. The same commit gives
# the same bytes. The version is the one in MODULE.bazel.
set -euo pipefail
cd "$(dirname "$0")/.."
source tools/toolchain.sh
programs=(examples/gallery examples/monitor apps/{adder,folio,helix,iris,sidewinder,tally})
version=$(sed -nE 's/^ *version = "([^"]*)",$/\1/p' MODULE.bazel | head -1)
name=brille-$version-x86_64-linux out=$PWD/build/release
[ -z "$(git status --porcelain --untracked-files=no)" ] || { echo "commit your changes first, since the package names its commit" >&2; exit 1; }

targets=()
for crate in "${programs[@]}"; do targets+=("//$crate:$(crate_name "$crate")"); done
tools/bazel.sh build "${targets[@]}"

work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
to=$work/$name
mkdir -p "$out" "$to/licenses/rattle/library"
for crate in "${programs[@]}"; do cp -L "bazel-bin/$crate/$(crate_name "$crate")" "$to/"; done
cp LICENSE NOTICE "$to/"
cp fonts/OFL-*.txt "$to/licenses/"
rattle=.toolchain/rattle-src
cp $rattle/rattle/LICENSE "$to/licenses/rattle/"
# Rattle has two of these. The second names the projects that parts of its library are from.
cp $rattle/NOTICE "$to/licenses/rattle/NOTICE"
cp $rattle/rattle/NOTICE "$to/licenses/rattle/NOTICE-third-parties"
(cd $rattle/rattle/library && find . -path '*third_party*' -type f \
  \( -iname 'LICEN[CS]E*' -o -iname 'COPYING*' -o -iname 'COPYRIGHT*' -o -iname 'NOTICE*' -o -iname 'UNLICENSE*' \) \
  -exec cp --parents -t "$to/licenses/rattle/library" {} +)

cat > "$to/README.txt" <<END
Brille $version

These are the sample programs of Brille, a UI library for Rattle:
https://github.com/pb3975/brille, at commit $(git rev-parse HEAD)

  gallery      all of the library's components
  monitor      what this computer is doing
  folio        a word processor, for .docx
  tally        a spreadsheet, for .xlsx
  adder        a calculator
  iris         pictures from nodes and wires
  helix        a viewer for molecules
  sidewinder   a pinball table

Each is one file that needs nothing else and installs nothing. Start one with ./gallery, for example. This is an alpha
that few people have used, so keep a copy of the documents that you open with it.

They need x86-64 Linux with an X11 display, which XWayland is too, and a processor with AVX2. Intel's Core processors
have it since 2013, and all of AMD's Ryzen do. On one that lacks it they can't say so, and end with "Illegal
instruction". This prints 0 there:

  grep -cw avx2 /proc/cpuinfo

Rattle's prover checked each of these programs, down to its machine code, for memory safety at least. The README of the
repository says what that means, and what it doesn't.

LICENSE and NOTICE are Brille's. The folder licenses has those of the fonts, of Rattle, and of the projects that parts
of Rattle's library are from.
END

rm -f "$out/$name.tar.gz"
tar --sort=name --format=gnu --mtime="@$(git log -1 --format=%ct)" --owner=0 --group=0 --numeric-owner --mode=u=rwX,go=rX \
  -C "$work" -cf - "$name" | gzip -9n > "$out/$name.tar.gz"
cd "$out" && sha256sum "$name.tar.gz" | tee SHA256SUMS
