#!/bin/bash
# library.sh: builds the standard library with Bazel, and copies it to where tools/build.sh looks.
set -euo pipefail
cd "$(dirname "$0")/.."
source tools/toolchain.sh
tools/bazel.sh build --output_groups=code "${library[@]/#/@rattle//library/}"
mkdir -p "$RATTLE_LIBRARY"
for crate in "${library[@]}"; do
  for extension in rti rtc rtb rtg rts rto; do
    cp -Lf "bazel-bin/external/rattle+/library/$crate/$crate.$extension" "$RATTLE_LIBRARY/"
  done
done
