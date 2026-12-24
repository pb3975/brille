#!/usr/bin/env python3
"""Reads what the patched benchmarks of Rune and GPUI print, a line for each frame, and prints the median and the 95th percentile."""
import sys

times = []
for line in sys.stdin:
    kind, *numbers = line.split() or [""]
    if kind == "S":  # When it began, the time until it was given to the GPU, that on the GPU, and all of it, in ns.
        times.append(float(numbers[3] if numbers[3] != "0" else numbers[1]) / 1e6)
    elif kind == "C":  # Rune's CPU painter, in ms.
        times.append(float(numbers[0]))
times.sort()
if not times:
    sys.exit("no frames")
print(f"{len(times)} frames: median {times[len(times) // 2]:.3f} ms, 95 % below {times[len(times) * 95 // 100]:.3f} ms")
