#!/usr/bin/env python3
"""Times the 48 cards of Brille, Rune and GPUI on one core of this computer, and with --gpu also on its graphics card.

    bench/measure.py OUT --rune FOLDER --gpui FOLDER [--gpu]

The folders are checkouts of the two with the patches from here. It builds all three for the same instructions of the CPU
and as fast as they get, then runs every case three times, in turns and each in a process of its own, and writes the time
of every frame into OUT. It goes on until the medians of three runs are within 3% or 0.01 ms of those of the three before.
Those of 120 frames a second don't have to be, since the clocks of the CPU and the card differ from run to run then.
bench/table.py makes the table from all runs.

The computer has to be quiet: one other busy core makes the painters a quarter slower. Before each run it waits until
it is, for a minute at most. A run in which other programs were busy is done again, up to four times, and each file says
how busy they were. All of it takes 20 to 60 minutes, or 50 to 150 with --gpu, and the first build of the two a few more.
To see first whether it works, add --frames 50 --rounds 1 --runs 1 --wait 0.
"""
import argparse
import hashlib
import json
import os
import platform
import re
import resource
import subprocess
import sys
import time
from pathlib import Path

import table

BENCH = Path(__file__).resolve().parent
BRILLE = BENCH.parent
COMMITS = {"rune": "6b12813ddc7f6b9ff3ba2060353fcb46e2cd7e8e", "gpui": "3a887c8b1ecff68d0783a5383626f877ffda44fb"}
# Rattle always builds for x86-64-v3, which has AVX2. Rust builds for any x86-64 unless it is told otherwise. The profiles
# that Rune and GPUI have for measuring link in less than the fastest way.
RUST = {"RUSTFLAGS": "-C target-cpu=x86-64-v3", "CARGO_PROFILE_PERF_LTO": "fat", "CARGO_PROFILE_PERF_CODEGEN_UNITS": "1",
        "CARGO_PROFILE_BENCH_LTO": "fat"}
APART = 0.03  # How far the medians of two rounds may be apart.
OTHERS = 2  # How busy other programs may be, in percent of the whole computer.

a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
a.add_argument("out", type=Path, help="a new folder for the samples")
a.add_argument("--rune", type=Path, required=True)
a.add_argument("--gpui", type=Path, required=True)
a.add_argument("--core", type=int, default=2, help="a logical CPU. The other one on the same core is used too.")
a.add_argument("--rounds", type=int, default=6, help="stops after this many rounds, though they differ")
a.add_argument("--least", type=int, default=2, help="how many rounds there are at least")
a.add_argument("--runs", type=int, default=3, help="in each round")
a.add_argument("--frames", type=int, default=1000)
a.add_argument("--wait", type=int, default=60, help="how many seconds it waits for a quiet computer")
a.add_argument("--gpu", action="store_true", help="Rune and GPUI on the graphics card as well")
a.add_argument("--brille", type=Path, help="a finished bench/cards, such as for a computer without Rattle")
a.add_argument("--unproved", action="store_true", help="takes Brille from tools/build.sh, which needs no Bazel")
a = a.parse_args()


def output(*command, cwd=BRILLE, **variables):
    done = subprocess.run(command, cwd=cwd, env=os.environ | variables, capture_output=True, text=True)
    if done.returncode:
        sys.exit(f"{done.stderr}{' '.join(map(str, command))} failed in {cwd}")
    return done.stdout.strip()


def patched(name, folder):
    """A checkout has to be at the commit, with the patch as it is here."""
    if not folder.is_dir():
        sys.exit(f"there is no folder {folder}")
    if output("git", "rev-parse", "HEAD", cwd=folder) != COMMITS[name]:
        sys.exit(f"{folder} isn't at {COMMITS[name]}")
    patch = BENCH / f"{name}.patch"
    if subprocess.run(["git", "apply", "--check", "--reverse", patch], cwd=folder, capture_output=True).returncode:
        sys.exit(f"{folder} doesn't have {patch} in it as it is here. Apply it there with git apply")


def build():
    """The three programs."""
    print("building", flush=True)
    if a.brille:
        brille = a.brille.resolve()
    elif a.unproved:
        output("tools/build.sh", "--o3", "bench/cards")
        brille = BRILLE / "build/o3/cards"
    else:
        output("tools/bazel.sh", "build", "//bench/cards")
        output("tools/bazel.sh", "shutdown")
        brille = BRILLE / "bazel-bin/bench/cards/cards"
    output("cargo", "build", "--profile", "perf", "-p", "cards", cwd=a.rune, **RUST)
    rune = a.rune.resolve() / "target/perf/cards"
    if a.gpu:
        # Before the long build of GPUI, since both stop without such a card.
        tried = subprocess.run([rune], env=os.environ | {"CARD_FRAMES": "1", "WAIT": "1"}, capture_output=True, text=True)
        if tried.returncode:
            why = tried.stderr.partition("\n\nthread ")[0].strip()  # What follows is only where Rune's program stopped.
            sys.exit(f"{why}\nRune finds no graphics card of its own with Vulkan here. Without --gpu, all is measured on the CPU")
    made = output("cargo", "bench", "--no-run", "-p", "gpui_platform", "--features", "bench-support", "--bench", "cards",
                  "--message-format=json", cwd=a.gpui, **RUST)
    gpui = [m["executable"] for m in map(json.loads, made.splitlines()) if m.get("executable") and m["target"]["name"] == "cards"]
    return {"brille": brille, "rune": rune, "gpui": gpui[-1]}


def cases(change, pace):
    """What runs, the options and variables for it, and what it has to say about its scene."""
    frames = {"CARDS": change, "CARD_FRAMES": str(a.frames), **({"PACED": "1"} if pace == "120" else {})}
    test, keep, full = ["--test", change], {"KEEP": "1"}, {"FULL": "1"}
    # NVIDIA's driver runs the card at its full clock for 2.5 to 3.5 seconds after a program begins, and then lowers it, since
    # the card is idle most of the time. 1000 frames after the second of warm-up can end later than that, and 600 don't.
    drawn = {**frames, "WAIT": "1", **({"CARD_FRAMES": str(min(600, a.frames))} if pace == "fast" else {})}
    painted, laid_out = "of 6656000 pixels", "Brille 0 of 6656000 pixels"
    rune, gpui = "4359 instances, 4262 glyphs", "4262 glyphs"
    # GPUI's switch for its counters of instructions and cycles, which take 1%.
    timed = {"BENCH_MEASUREMENT": "wall-time"}
    found = [
        ("brille-list", "brille", [], {**frames, "NO_PAINT": "1"}, laid_out),
        ("rune-list", "rune", ["list"], frames, rune),
        ("gpui-list", "gpui", test, {**frames, **timed, "NO_GPU": "1"}, gpui),
        ("brille", "brille", [], frames, painted),
        ("rune-cpu", "rune", ["cpu"], frames, rune),
    ]
    if a.gpu:
        found += [
            ("rune-gpu", "rune", [], drawn, "instances=4359..4359"),
            ("gpui-gpu", "gpui", test, {**drawn, **timed}, gpui),
        ]
    if a.gpu and (change, pace) == ("one", "fast"):
        found += [
            ("rune-gpu-keep", "rune", [], {**drawn, **keep}, "instances=4359..4359"),
            ("gpui-gpu-keep", "gpui", test, {**drawn, **timed, **keep}, gpui),
        ]
    if pace == "fast":
        found.append(("rune-cpu-12", "rune", ["cpu"], frames, rune))
    if (change, pace) == ("all", "fast"):
        found += [
            ("brille-full", "brille", [], {**frames, **full}, "Brille 6656000 " + painted),
            ("rune-cpu-full", "rune", ["cpu"], {**frames, **full}, "Rune painted 100.0%"),
            ("rune-cpu-12-full", "rune", ["cpu"], {**frames, **full}, "Rune painted 100.0%"),
        ]
    if (change, pace) == ("one", "fast"):
        found += [
            ("rune-list-keep", "rune", ["list"], {**frames, **keep}, rune),
            ("gpui-list-keep", "gpui", test, {**frames, **timed, **keep, "NO_GPU": "1"}, gpui),
            ("rune-cpu-keep", "rune", ["cpu"], {**frames, **keep}, rune),
        ]
    return found


beside = Path(f"/sys/devices/system/cpu/cpu{a.core}/topology/thread_siblings_list").read_text()
CORE = {a.core, *(int(n) for span in beside.split(",") for n in range(int(span.split("-")[0]), int(span.split("-")[-1]) + 1))}
ALL = os.sched_getaffinity(0)


def ticks():
    """The time that each logical CPU was busy and that it was there, in hundredths of a second."""
    lines = [line.split() for line in Path("/proc/stat").read_text().splitlines()]
    each = {line[0][3:]: [int(v) for v in line[1:9]] for line in lines if line[0].startswith("cpu")}
    return {int(name or -1): (sum(v) - v[3] - v[4], sum(v)) for name, v in each.items()}


def busy():
    """How busy each of our two threads and the whole computer are during a second, in percent."""
    before = ticks()
    time.sleep(1)
    after = ticks()
    return [100 * (after[n][0] - before[n][0]) / max(1, after[n][1] - before[n][1]) for n in (a.core, max(CORE - {a.core}, default=a.core), -1)]


def card():
    """How busy the graphics card is, in percent. None if nothing says so: only NVIDIA's driver has this program."""
    try:
        done = subprocess.run(["nvidia-smi", "--query-gpu=utilization.gpu", "--format=csv,noheader,nounits"], capture_output=True, text=True)
    except OSError:
        return None
    first = re.match(r"\d+", done.stdout)
    return int(first[0]) if first else None


def fill_caches():
    """Runs each on the card once, and drops the times. The driver keeps the shaders in a file, but only if there is a folder
    for it. Without them it begins with worse ones for the first seconds, which made the card take twice as long for Rune."""
    Path(os.environ.get("XDG_CACHE_HOME") or Path.home() / ".cache").mkdir(parents=True, exist_ok=True)
    for change in ("all", "one"):
        for name, program, options, variables, _ in cases(change, "fast"):
            if "-gpu" in name:
                output(programs[program], *options, cwd=a.out, **variables)


def run(name, program, options, variables, sign):
    """One process. What it printed goes into a file, and all but the frames gets a # before it."""
    clean = {k: v for k, v in os.environ.items() if not re.match(r"CARD|BENCH_MEASUREMENT|NO_STAMPS|RUNE_|GPUI_|PACED|FULL|WAIT|SNAP|KEEP|NO_PAINT|NO_GPU|(WAYLAND_)?DISPLAY", k)}
    on_card = "-gpu-" in name
    cores = ALL if "-12-" in name or on_card else CORE
    for _ in range(5):
        until = time.monotonic() + a.wait
        while True:
            own, beside, whole = busy()
            drawing = card() if on_card else None
            was_quiet = own < 10 and beside < 10 and whole < OTHERS and (drawing or 0) < 10
            if was_quiet or time.monotonic() > until:
                break
        before, used = ticks()[-1], sum(resource.getrusage(resource.RUSAGE_CHILDREN)[:2])
        done = subprocess.run([program, *options], env=clean | variables, capture_output=True, text=True, timeout=600,
                              cwd=a.out, preexec_fn=lambda: os.sched_setaffinity(0, cores))
        after, used = ticks()[-1], sum(resource.getrusage(resource.RUSAGE_CHILDREN)[:2]) - used
        others = max(0.0, 100 * (after[0] - before[0] - 100 * used) / (after[1] - before[1]))
        is_quiet = was_quiet and others < OTHERS
        if is_quiet:
            break
    lines = done.stdout.splitlines()
    frames = [line for line in lines if re.match(r"S \d", line)]
    said = [line for line in done.stderr.splitlines() + lines if line and not re.match(r"S \d", line)]
    if done.returncode or len(frames) != int(variables["CARD_FRAMES"]) or not any(sign in line for line in said):
        sys.exit(f"{name} printed {len(frames)} frames, and:\n" + "\n".join(said))
    command = " ".join([*(f"{k}={v}" for k, v in variables.items()), "cards", *options])
    head = [f"{command} on {len(cores)} logical CPUs",
            f"busy before: this core {own:.0f} %, its other thread {beside:.0f} %, all {whole:.0f} %, and others during it {others:.0f} %",
            *([f"graphics card busy before: {'unknown' if drawing is None else f'{drawing} %'}"] if on_card else []), *said]
    (a.out / f"{name}.txt").write_text("".join(f"# {line}\n" for line in head) + "\n".join(frames) + "\n")
    print(name, "" if is_quiet else "while the computer was busy", flush=True)


def apart(pace):
    """How far the medians of the last round are from those of the one before, at most, and where. Only of the times that
    are in the table."""
    found, _ = table.runs(a.out)
    shown = {(program, which) for _, programs, which, _ in table.ROWS for program in programs}
    middle = lambda some: table.statistics.median(m for m, _ in some)
    pairs = [(middle(some[-a.runs:]), middle(some[-2 * a.runs:-a.runs]), key) for key, some in found.items()]
    return max((abs(new / old - 1) if abs(new - old) > 0.01 else 0, key[0], key[1])
               for new, old, key in pairs if key[2] == pace and (key[0], key[3]) in shown)


def about():
    """The computer and the versions."""
    cpu = re.search(r"model name\s*: (.*)", Path("/proc/cpuinfo").read_text())[1]
    governor = Path(f"/sys/devices/system/cpu/cpu{a.core}/cpufreq/scaling_governor")
    if a.brille:
        brille = f"a finished program, SHA-256 {hashlib.sha256(a.brille.read_bytes()).hexdigest()}"
    else:
        changed = ", with changes" if output("git", "status", "--porcelain", "-uno") else ""
        brille = f"{output('git', 'rev-parse', 'HEAD')}{changed}, {'not proved' if a.unproved else 'proved'}"
    return "\n".join([
        f"CPU: {cpu}, logical CPUs {' and '.join(map(str, sorted(CORE)))}, governor {governor.read_text().strip() if governor.exists() else 'unknown'}",
        f"Linux {platform.release()}, {time.strftime('%Y-%m-%d')}, load {os.getloadavg()[0]:.1f} before",
        f"Brille {brille}",
        f"Rune {COMMITS['rune']}, {output('rustc', '--version', cwd=a.rune)}",
        f"GPUI {COMMITS['gpui']}, {output('rustc', '--version', cwd=a.gpui)}",
        " ".join(f"{k}={v}" for k, v in RUST.items()),
        f"Each run has {a.frames} frames. Those before don't count: 240, and a second",
        *([f"One right after the other on the graphics card, a run has {min(600, a.frames)} frames, before the driver lowers its clock"] if a.gpu else []),
        *(["Without nvidia-smi, nobody checked that the graphics card had nothing else to do"] if a.gpu and card() is None else []),
    ]) + "\n"


a.out = a.out.resolve()
if a.out.exists():
    sys.exit(f"{a.out} is there already. The samples need a new folder")
for name in COMMITS:
    patched(name, getattr(a, name))
programs = build()
a.out.mkdir(parents=True)
(a.out / "about.txt").write_text(about())
if a.gpu:
    fill_caches()
number = 0
for turns in range(1, a.rounds + 1):
    for _ in range(a.runs):
        number += 1
        turn = [(f"{name}-{change}-{pace}-{number}", programs[program], options, variables, sign)
                for change in ("all", "one") for pace in ("fast", "120")
                for name, program, options, variables, sign in cases(change, pace)]
        for one in turn if number % 2 else reversed(turn):
            run(*one)
    if turns > 1:
        for pace in ("120", "fast"):
            most, name, change = apart(pace)
            print(f"round {turns}, {pace}: medians within {100 * most:.1f}% of those of the round before, at most in {name}-{change}", flush=True)
        if most <= APART and turns >= a.least:
            break
print((a.out / "about.txt").read_text(), flush=True)
subprocess.run([sys.executable, BENCH / "table.py", a.out], check=True)
