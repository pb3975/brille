#!/bin/bash
# package.sh [OPTION]...: packs the proved programs that tools/packed.txt names, with the licenses of all that is in them,
# in build/release. The options are Bazel's.
#
# That file, and MODULE.bazel with the name and the version of the package, are in the repository that this is called
# from: see toolchain.sh. Each line has a folder and what README.txt says of the program. It is packed as brille-NAME, so
# that it can't take the place of another one with a simple name.
#
# This has Bazel prove what isn't proved yet, so it needs what `tools/get-rattle.sh --proofs` gets. The same commit gives
# the same bytes.
set -euo pipefail
# shellcheck source=tools/toolchain.sh
source "$(dirname "$0")/toolchain.sh"
module() { sed -nE "s/^.*\b$1 = \"([^\"]*)\".*/\1/p" MODULE.bazel | head -1; }
repository=$(module name) version=$(module version)
name=$repository-$version-x86_64-linux out=$PWD/build/release
[ -z "$(git status --porcelain --untracked-files=no)" ] || stop "commit your changes first, since the package names its commit"

crates=() targets=() programs=
while read -r crate does; do
  crates+=("$crate")
  targets+=("//$crate:$(crate_name "$crate")")
  programs+=$(printf '  %-19s%s' "brille-$(crate_name "$crate")" "$does")$'\n'
done < tools/packed.txt
"${brille}tools/bazel.sh" build "$@" "${targets[@]}"

work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
to=$work/$name
mkdir -p "$out" "$to/licenses/rattle/library"
for crate in "${crates[@]}"; do cp -L "bazel-bin/$crate/$(crate_name "$crate")" "$to/brille-$(crate_name "$crate")"; done
cp LICENSE NOTICE "$to/"
cp fonts/OFL-*.txt "$to/licenses/"
rattle=$toolchain/rattle-src
cp "$rattle/rattle/LICENSE" "$to/licenses/rattle/"
# Rattle has two of these. The second names the projects that parts of its library are from.
cp "$rattle/NOTICE" "$to/licenses/rattle/NOTICE"
cp "$rattle/rattle/NOTICE" "$to/licenses/rattle/NOTICE-third-parties"
(cd "$rattle/rattle/library" && find . -path '*third_party*' -type f ! -name '*.rt' \
  \( -iname 'LICEN[CS]E*' -o -iname 'COPYING*' -o -iname 'COPYRIGHT*' -o -iname 'NOTICE*' -o -iname 'UNLICENSE*' \) \
  -exec cp --parents -t "$to/licenses/rattle/library" {} +)

first=$(crate_name "${crates[0]}")
cat > "$to/README.txt" <<END
$repository $version

Programs made with Brille, a UI library for Rattle. They are from
https://github.com/pb3975/$repository, at commit $(git rev-parse HEAD)

$programs
Each is one file that needs nothing else and installs nothing. Start one with ./brille-$first, for example, or see
what else it does with ./brille-$first --help. This is an alpha that few people have used, so keep a copy of what you
open with one of them.

They need x86-64 Linux with an X11 display, which XWayland is too, and a processor with AVX2. Intel's Core processors
have it since 2013, and all of AMD's Ryzen do. On one that lacks it they can't say so, and end with "Illegal
instruction". This prints 0 there:

  grep -cw avx2 /proc/cpuinfo

Rattle's prover checked each of these programs, down to its machine code, for memory safety. Rattle is a research
preview with known holes. The README of the repository says what the proofs mean, and what they don't.

LICENSE and NOTICE are those of the programs and of Brille, which is in each of them. The folder licenses has those of
the fonts, of Rattle, and of the projects that parts of Rattle's library are from.
END

rm -f "$out/$name.tar.gz"
tar --sort=name --format=gnu --mtime="@$(git log -1 --format=%ct)" --owner=0 --group=0 --numeric-owner --mode=u=rwX,go=rX \
  -C "$work" -cf - "$name" | gzip -9n > "$out/$name.tar.gz"
cd "$out" && sha256sum "$name.tar.gz" | tee SHA256SUMS
