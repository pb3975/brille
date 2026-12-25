#!/usr/bin/env python3
"""Makes the tables of bench/README.md from the times of single frames.

    bench/table.py FOLDER         the table of all runs in it, such as bench/samples/3900x
    PROGRAM | bench/table.py      the median of one run

A run is a file PROGRAM-CHANGE-PACE-NUMBER.txt with what the program printed. Each frame of it is a line, which is either
"S", when it began, the time until it was given to the graphics card or was laid out, that on the card, and all of it,
in nanoseconds, or "C" and all of it in milliseconds, as Rune's own painter on the CPU gave it in the first measurement.
"""
import re
import statistics
import sys
from pathlib import Path

PREPARED, DONE = "prepared", "done"
ALL, ONE = ("all", "every badge changes"), ("one", "one badge changes")
KEPT = ("one", "one badge changes, and the app keeps the other cards")
WHOLE = ("all", "every pixel drawn again")
# The rows: what they say, the programs in each column, which time, and what changes.
ROWS = [
    ("Prepared on one core", ("brille-list", "rune-list", "gpui-list"), PREPARED, (ALL, ONE)),
    ("Prepared on one core", (None, "rune-list-keep", "gpui-list-keep"), PREPARED, [KEPT]),
    ("Painted on one core", ("brille", "rune-cpu", None), DONE, (ALL, ONE)),
    ("Painted on one core", (None, "rune-cpu-keep", None), DONE, [KEPT]),
    ("Painted on one core", ("brille-full", "rune-cpu-full", None), DONE, [WHOLE]),
    ("Painted with up to 12 threads", (None, "rune-cpu-12", None), DONE, (ALL, ONE)),
    ("Painted with up to 12 threads", (None, "rune-cpu-12-full", None), DONE, [WHOLE]),
    ("On the graphics card", (None, "rune-gpu", "gpui-gpu"), DONE, (ALL, ONE)),
    ("On the graphics card", (None, "rune-gpu-keep", "gpui-gpu-keep"), DONE, [KEPT]),
]
PACES = {"fast": "One frame right after the other", "120": "120 frames a second"}


def both(times):
    """The median, and what 95% of the frames are not above."""
    return statistics.median(times), sorted(times)[-(-len(times) * 95 // 100) - 1]


def read(lines):
    """The times of each kind in ms, one for each frame."""
    prepared, done = [], []
    for line in lines:
        kind, *numbers = line.split() or [""]
        if kind == "S":
            prepared.append(int(numbers[1]) / 1e6)
            if numbers[3] != "0":
                done.append(int(numbers[3]) / 1e6)
        elif kind == "C":
            done.append(float(numbers[0]))
    return {PREPARED: prepared, DONE: done}


def runs(folder):
    """The median and the 95% of every run in turn, by its program, change, pace and which time. And the runs during or
    before which the computer was busy with something else: before the first measurement's by 8%, and later by 2%."""
    found, busy = {}, []
    for path in sorted(folder.glob("*.txt"), key=lambda path: (len(path.stem), path.stem)):
        text = path.read_text()
        load = re.search(r"^# busy before: this core (\d+) %, its other thread (\d+) %, all (\d+) %(?:.* during it (\d+) %)?", text, re.M)
        if load and (max(int(load[1]), int(load[2])) > 10 or max(int(load[3]), int(load[4] or 0)) > (8 if load[4] is None else 2)):
            busy.append(path.stem)
        name = re.fullmatch(r"(.+)-(all|one)-(fast|120)-\d+", path.stem)
        if name:
            for which, times in read(text.splitlines()).items():
                if times:
                    found.setdefault((*name.groups(), which), []).append(both(times))
        # Brille's program of the first measurement printed no single frames, but only these two for each case.
        for change, how, middle, most in re.findall(r"brille (all|one) (.+?): .* whole frame ([\d.]+) ms, p95 ([\d.]+) ms", text):
            program = "brille-full" if how == "full repaint" else "brille"
            found.setdefault((program, change, "fast", DONE), []).append((float(middle), float(most)))
    return found, busy


def cell(some):
    return " / ".join(f"{statistics.median(times):.2f}" for times in zip(*some)) if some else "–"


def main():
    if len(sys.argv) < 2:
        times = read(sys.stdin)
        times = times[DONE] or times[PREPARED]
        if not times:
            sys.exit("no frames")
        print("{} frames: median {:.3f} ms, 95% within {:.3f} ms".format(len(times), *both(times)))
        return
    found, busy = runs(Path(sys.argv[1]))
    for pace, title in PACES.items():
        if not any(key[2] == pace for key in found):
            continue
        print(f"| {title}, in ms: median / 95% within | Brille | Rune | GPUI |\n|---|---|---|---|")
        for label, programs, which, changes in ROWS:
            for change, words in changes:
                some = [found.get((program, change, pace, which)) for program in programs]
                if any(some):
                    print(f"| {label}, {words} | {' | '.join(map(cell, some))} |")
        print()
    counts = sorted({len(some) for some in found.values()})
    print(f"Each number is the median of {' or '.join(map(str, counts))} run{'s' * (counts != [1])}.")
    if busy:
        print(f"{len(busy)} runs were on a busy computer, which makes these times longer: {' '.join(busy)}")


if __name__ == "__main__":
    main()
