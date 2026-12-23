#!/usr/bin/env python3
"""rune_frames.py PROGRAM N [LABEL]: how long a frame takes in Rune's headless loop.

It is the difference between a long run and a short one, so that starting up doesn't count. With a LABEL,
the program may use every core. Without one, it is measured on one core and then on sixteen.
"""
import os
import subprocess
import sys
import time

program, count = sys.argv[1], int(sys.argv[2])
if len(sys.argv) > 3:
    limits = [(None, sys.argv[3])]
else:
    limits = [("2", "1 core"), ("0-15", "up to 12 threads")]


def seconds(frames, change, cores):
    command = (["taskset", "-c", cores] if cores else []) + [program, "--frames", str(frames)]
    start = time.perf_counter()
    done = subprocess.run(command, env=os.environ | {"CARDS": change}, capture_output=True, text=True)
    end = time.perf_counter()
    if done.returncode or "error" in done.stderr.lower():
        sys.exit(done.stdout[-300:] + done.stderr[-400:])
    return end - start


for change in ("all", "one"):
    for cores, name in limits:
        runs = sorted((seconds(count + 20, change, cores) - seconds(20, change, cores)) / count * 1000 for _ in range(3))
        print(f"rune, {change} changing, {name}: {', '.join(f'{r:.3f}' for r in runs)} ms a frame", flush=True)
