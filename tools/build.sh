#!/bin/bash
# build.sh [--o3] [--tests] CRATE...: builds these crates with no proofs, and prints where each program is.
#
# A crate is a folder with a BUILD.bazel, such as examples/hello, and this reads its name and its dependencies from
# there. A library, or any crate with --tests, becomes the program that runs its tests. Bazel makes proved builds.
set -euo pipefail
cd "$(dirname "$0")/.."
source tools/toolchain.sh
[ -x "$RATTLE" ] || { echo "there is no compiler at $RATTLE. tools/get-rattle.sh gets one" >&2; exit 1; }

level=dev tests= options=()
while [[ ${1:-} == --* ]]; do
  case $1 in
    --o3) level=o3 options+=(-O3) ;;
    --tests) tests=yes ;;
    *) echo "usage: tools/build.sh [--o3] [--tests] CRATE..." >&2; exit 2 ;;
  esac
  shift
done

below=() interfaces=()
for name in "${library[@]}"; do
  below+=("$name=$RATTLE_LIBRARY/$name.rti")
  interfaces+=(--interface "$RATTLE_LIBRARY/$name.rti" --codegen-interface "$RATTLE_LIBRARY/$name.rtc")
done

# Every crate below one, dependencies first, as the compiler takes them.
declare -A seen
visit() {
  [ -z "${seen[$1]:-}" ] || return 0
  seen[$1]=yes
  local dep names=core,std
  for dep in $(crate_deps "$1"); do visit "$dep"; names+=,$(crate_name "$dep"); done
  folders+=("$1")
  crates+=("$(crate_name "$1")=$(crate_root "$1"),$names")
}

quietly() { "$@" 2> >(grep -v '^note: this build checks no proof' >&2); }

# `rattle build` makes a program from source, but can't keep a crate's tests. So this goes step by step, as Bazel does,
# for the crate, those below it, and the program that runs the tests.
build_tests() {
  local folder name out=build/tests/$1 objects=() deps
  rm -rf "$out"; mkdir -p "$out"
  for folder in "${folders[@]}"; do
    name=$(crate_name "$folder")
    deps=$(for dep in $(crate_deps "$folder"); do crate_name "$dep"; done)
    one_crate "$name" "$(crate_root "$folder")" "$([ "$name" = "$1" ] && echo --tests)" $deps || return 1
  done
  one_crate harness tools/harness/main.rt "" "$1" || return 1
  "$RATTLE" link --unproved --library-crates "$library_names" --crate-name harness --output "$out/$1" \
    $(printf "$RATTLE_LIBRARY/%s.rts\n" "${library[@]}") "${objects[@]}" || return 1
  echo "$out/$1"
}

# one_crate NAME ROOT --tests|"" DEPENDENCY...: adds its object to `objects`.
one_crate() {
  local name=$1 root=$2 keep=$3 dep exports own
  exports=("$RATTLE_LIBRARY"/*.rtg $(ls "$out"/*.rtg 2> /dev/null || true))
  own=(--library-crates "$library_names" --crate-name "$name" "${interfaces[@]}")
  for dep in "${@:4}"; do own+=(--interface "$out/$dep.rti" --codegen-interface "$out/$dep.rtc"); done
  if [ -n "$keep" ]; then
    "$RATTLE" test-list "${own[@]}" --output "$out/$name.list" "$root" || return 1
    own+=(--tests)
  fi
  "$RATTLE" interface "${own[@]}" --codegen-output "$out/$name.rtc" --output "$out/$name.rti" "$root" || return 1
  "$RATTLE" bodies "${own[@]}" --export-output "$out/$name.rtg" --output "$out/$name.rtb" "$root" || return 1
  "$RATTLE" object --library-crates "$library_names" --crate-name "$name" --output "$out/$name.rts" "$out/$name.rtb" \
    "${exports[@]}" || return 1
  objects+=("$out/$name.rts")
}

for crate; do
  crate=${crate%/} name=$(crate_name "${crate%/}")
  seen=() crates=() folders=()
  visit "$crate"
  if [ -n "$tests" ] || [ ! -e "$crate/src/main.rt" ]; then
    build_tests "$name"
    continue
  fi
  mkdir -p "build/$level"
  quietly "$RATTLE" build --unproved "${options[@]}" --library-crates "$library_names" --crate-name "$name" \
    --output "build/$level/$name" "${below[@]}" "${crates[@]}"
  echo "build/$level/$name"
done
