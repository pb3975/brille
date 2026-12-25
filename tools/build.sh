#!/bin/bash
# build.sh [--o3] [--tests] CRATE...: builds these crates with no proofs, and prints where each program is.
#
# A crate is a folder with a BUILD.bazel, such as examples/hello, and this reads its name and its dependencies from
# there. A library, or any crate with --tests, becomes the program that runs its tests. Bazel makes proved builds.
#
# The crates and build/ are in the repository that this is called from, which can be another than Brille: see
# toolchain.sh.
set -euo pipefail
# shellcheck source=tools/toolchain.sh
source "$(dirname "$0")/toolchain.sh"
IFS=$'\n'  # A folder can have a space in its name.
[ -x "$RATTLE" ] || stop "there is no compiler at $RATTLE. ${brille}tools/get-rattle.sh gets one"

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
declare -A named made
visit() {
  local dep label name names=core,std
  name=$(crate_name "$1")
  [ -n "$name" ] || stop "$1/BUILD.bazel has no line with only a name, such as: name = \"hello\","
  [ "${named[$name]:-$1}" = "$1" ] || same_name "$1" "${named[$name]}"
  [ -z "${named[$name]:-}" ] || return 0
  named[$name]=$1
  for label in $(crate_labels "$1"); do
    dep=$(label_folder "$1" "$label")
    [ -e "$dep/BUILD.bazel" ] || stop "$1/BUILD.bazel needs \"$label\", but there is no $dep/BUILD.bazel"
    visit "$dep"
    check_label "$1" "$label" "$dep"
    names+=,$(crate_name "$dep")
  done
  folders+=("$1")
  crates+=("$name=$(crate_root "$1"),$names")
}

# check_label CRATE LABEL FOLDER: stops where Bazel would. Without a colon, a label means the crate named like its folder.
check_label() {
  local name folder=${2%%:*} label
  name=$(crate_name "$3")
  if [ "${folder##*/}" = "$name" ]; then label=$folder; else label=$folder:$name; fi
  [ "$2" = "$label" ] || [ "$2" = "$folder:$name" ] || stop "$1/BUILD.bazel needs \"$2\", but the crate there is \"$label\""
  ! is_program "$3" || stop "$1/BUILD.bazel needs \"$2\", but that is a rattle_binary. A crate for others is a rattle_library"
}
same_name() { stop "$1 and $2 are both crates named $(crate_name "$1"), so rename one"; }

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
  one_crate harness "${brille}tools/harness/main.rt" "" "$1" || return 1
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
  crate=$(no_option "$(realpath -m --relative-to=. -- "$crate")") crates=() folders=() named=()
  for name in "${library[@]}" ${tests:+harness}; do named[$name]="one of Rattle's"; done
  [ -e "$crate/BUILD.bazel" ] || stop "there is no $crate/BUILD.bazel in $PWD"
  visit "$crate"
  name=$(crate_name "$crate")
  [ "${made[$name]:-$crate}" = "$crate" ] || same_name "$crate" "${made[$name]}"
  made[$name]=$crate
  if [ -n "$tests" ] || [ ! -e "$crate/src/main.rt" ]; then
    build_tests "$name"
    continue
  fi
  mkdir -p "build/$level"
  "$RATTLE" build --unproved "${options[@]}" --library-crates "$library_names" --crate-name "$name" \
    --output "build/$level/$name" "${below[@]}" "${crates[@]}"
  echo "build/$level/$name"
done
