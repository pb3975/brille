#!/usr/bin/env python3
"""Times the 48 cards of Brille, Rune and GPUI on one core of this computer. It needs no graphics card.

    bench/measure.py OUT --rune FOLDER --gpui FOLDER

The folders are checkouts of the two with the patches from here. It builds all three, then runs every case three times,
in turns and each in a process of its own, and writes the time of every frame into OUT. bench/table.py makes the table
from them. The computer has to be quiet: before each run it waits until it is, for a minute at most, and notes how busy
it was. Then it takes about 10 minutes, and the first build of the two a few more.
"""
import argparse
import json
import os
import platform
import re
import subprocess
import sys
import time
from pathlib import Path

BENCH = Path(__file__).resolve().parent
BRILLE = BENCH.parent
COMMITS = {"rune": "6b12813ddc7f6b9ff3ba2060353fcb46e2cd7e8e", "gpui": "3a887c8b1ecff68d0783a5383626f877ffda44fb"}
WARM = 240  # Frames before those that count. Each program leaves out as many.

a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
a.add_argument("out", type=Path, help="a new folder for the samples")
a.add_argument("--rune", type=Path, required=True)
a.add_argument("--gpui", type=Path, required=True)
a.add_argument("--core", type=int, default=2)
a.add_argument("--runs", type=int, default=3)
a.add_argument("--frames", type=int, default=1000)
a.add_argument("--wait", type=int, default=60, help="how many seconds it waits for a quiet computer")
a.add_argument("--unproved", action="store_true", help="takes Brille from tools/build.sh, which needs no Bazel")
a = a.parse_args()


def output(*command, cwd=BRILLE):
    done = subprocess.run(command, cwd=cwd, capture_output=True, text=True)
    if done.returncode:
        sys.exit(f"{done.stderr}{' '.join(map(str, command))} failed in {cwd}")
    return done.stdout.strip()


def patched(name, folder):
    """A checkout has to be at the commit, with the patch as it is here."""
    if output("git", "rev-parse", "HEAD", cwd=folder) != COMMITS[name]:
        sys.exit(f"{folder} isn't at {COMMITS[name]}")
    output("git", "apply", "--check", "--reverse", BENCH / f"{name}.patch", cwd=folder)


def build():
    """The three programs."""
    print("building", flush=True)
    if a.unproved:
        output("tools/build.sh", "--o3", "bench/cards")
        brille = BRILLE / "build/o3/cards"
    else:
        output("tools/bazel.sh", "build", "//bench/cards")
        output("tools/bazel.sh", "shutdown")
        brille = BRILLE / "bazel-bin/bench/cards/cards"
    output("cargo", "build", "--profile", "perf", "-p", "cards", cwd=a.rune)
    made = output("cargo", "bench", "--no-run", "-p", "gpui_platform", "--features", "bench-support", "--bench", "cards",
                  "--message-format=json", cwd=a.gpui)
    gpui = [m["executable"] for m in map(json.loads, made.splitlines()) if m.get("executable") and m["target"]["name"] == "cards"]
    return {"brille": brille, "rune": a.rune.resolve() / "target/perf/cards", "gpui": gpui[-1]}


def cases(change, pace):
    """What runs, the options and variables for it, and what it has to say about its scene."""
    frames = {"CARDS": change, "CARD_FRAMES": str(a.frames), **({"PACED": "1"} if pace == "120" else {})}
    painter = ["--frames", str(WARM + a.frames), "--fps", "120", *(["--realtime"] if pace == "120" else [])]
    return [
        ("brille", "brille", [], frames, "of 6656000 pixels"),
        ("rune-cpu", "rune", painter, {"CARDS": change, "CPU_SAMPLES": "1", "RUNE_CPU_FIRST": "only"}, "CpuPainter 2560x2600"),
        ("rune-list", "rune", ["list"], frames, "4359 instances, 4262 glyphs"),
        ("gpui-list", "gpui", ["--test", change], {**frames, "NO_GPU": "1"}, "4262 glyphs"),
        *([("brille-full", "brille", [], {**frames, "FULL": "1"}, "Brille 6656000 of 6656000 pixels")] if change == "all" else []),
    ]


def busy():
    """How busy this core, the other thread on it, and all of them are during a second, in percent."""
    beside = Path(f"/sys/devices/system/cpu/cpu{a.core}/topology/thread_siblings_list").read_text()
    pair = [int(n) for n in re.findall(r"\d+", beside)]
    other = next((n for n in pair if n != a.core), a.core)

    def ticks():
        lines = Path("/proc/stat").read_text().splitlines()
        return [[int(v) for v in line.split()[1:9]] for name in ("cpu", f"cpu{a.core}", f"cpu{other}")
                for line in lines if line.split()[0] == name]
    before = ticks()
    time.sleep(1)
    whole, own, beside = (100 - 100 * (y[3] - x[3]) / max(1, sum(y) - sum(x)) for x, y in zip(before, ticks()))
    return own, beside, whole


def run(name, program, options, variables, sign):
    """One process. What it printed goes into a file, and all but the frames gets a # before it."""
    until = time.monotonic() + a.wait
    while True:
        own, beside, whole = busy()
        is_quiet = own < 10 and beside < 10 and whole < 8
        if is_quiet or time.monotonic() > until:
            break
    clean = {k: v for k, v in os.environ.items() if not re.match(r"CARD|RUNE_|GPUI_|PACED|FULL|WAIT|SNAP|NO_GPU|(WAYLAND_)?DISPLAY", k)}
    done = subprocess.run([program, *options], env=clean | variables, capture_output=True, text=True, timeout=600,
                          cwd=a.out, preexec_fn=lambda: os.sched_setaffinity(0, {a.core}))
    lines = done.stdout.splitlines()
    frames = [line for line in lines if re.match(r"[SC] \d", line)]
    others = [line for line in done.stderr.splitlines() + lines if line and not re.match(r"[SC] \d", line)]
    if done.returncode or len(frames) != a.frames or not any(sign in line for line in others):
        sys.exit(f"{name} printed {len(frames)} frames, and:\n" + "\n".join(others))
    command = " ".join([*(f"{k}={v}" for k, v in variables.items()), "cards", *options])
    head = [command, f"busy before: this core {own:.0f} %, its other thread {beside:.0f} %, all {whole:.0f} %", *others]
    (a.out / f"{name}.txt").write_text("".join(f"# {line}\n" for line in head) + "\n".join(frames) + "\n")
    print(name, "" if is_quiet else "while the computer was busy", flush=True)


def about():
    """The computer and the versions."""
    cpu = re.search(r"model name\s*: (.*)", Path("/proc/cpuinfo").read_text())[1]
    governor = Path(f"/sys/devices/system/cpu/cpu{a.core}/cpufreq/scaling_governor")
    commit = output("git", "rev-parse", "HEAD") + (", with changes" if output("git", "status", "--porcelain", "-uno") else "")
    return "\n".join([
        f"CPU: {cpu}, logical CPU {a.core}, governor {governor.read_text().strip() if governor.exists() else 'unknown'}",
        f"Linux {platform.release()}",
        f"Brille {commit}, {'not proved' if a.unproved else 'proved'}",
        f"Rune {COMMITS['rune']}, {output('rustc', '--version', cwd=a.rune)}",
        f"GPUI {COMMITS['gpui']}, {output('rustc', '--version', cwd=a.gpui)}",
        f"{a.runs} run{'s' * (a.runs != 1)} of {a.frames} frames, after {WARM} that don't count",
    ]) + "\n"


for name in COMMITS:
    patched(name, getattr(a, name))
programs = build()
a.out = a.out.resolve()
a.out.mkdir(parents=True)
(a.out / "about.txt").write_text(about())
for number in range(1, a.runs + 1):
    turn = [(f"{name}-{change}-{pace}-{number}", programs[program], options, variables, sign)
            for change in ("all", "one") for pace in ("fast", "120")
            for name, program, options, variables, sign in cases(change, pace)]
    for one in turn if number % 2 else reversed(turn):
        run(*one)
print((a.out / "about.txt").read_text())
subprocess.run([sys.executable, BENCH / "table.py", a.out], check=True)
