#!/usr/bin/env python3
"""Measures the board, the gallery and the monitor: drawing with no window, and then windows on a private display, of Xvfb.

    tools/build.sh examples/gallery examples/monitor
    tools/build.sh --o3 examples/gallery examples/monitor bench/board
    bench/window.py

It gives the median of 21 runs, in turns, for the mean time of the board's frames, of which a run has 300, or 12 if all
of 10,000 rows have elements, for the time that all of 3200x2000 pixels of the gallery take, and for the time from its start until
its first frame is on the display. Then the memory of the gallery, 3 seconds after its start, and how much of a core the
monitor takes in 20 seconds. The app has one core for itself, and the display another.
"""
import mmap
import os
import re
import statistics
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import window_test  # noqa: E402

RUNS = 21
LEVELS = ("o3", "dev")
SCENES = {"controls": [], **{name: ["--scene", name] for name in ("fields", "surfaces", "dialog")}}


def core(cpu):
    """The logical CPUs of the core that has this one."""
    beside = Path(f"/sys/devices/system/cpu/cpu{cpu}/topology/thread_siblings_list").read_text()
    return {n for span in beside.split(",") for n in range(int(span.split("-")[0]), int(span.split("-")[-1]) + 1)}


OURS, SERVER = core(2), core(4)
ON_OURS = ["taskset", "-c", ",".join(map(str, sorted(OURS)))]


def show(command):
    print("$", " ".join(command), flush=True)


def whole(level, scene):
    """The time that the first frame takes, which draws all pixels."""
    command = [f"build/{level}/gallery", *SCENES[scene], "--size", "1600x1000", "--scale", "2", "--script", "-", "--bench", "0.001"]
    said = subprocess.run([*ON_OURS, *command], cwd=ROOT, input="settle\n", capture_output=True, text=True, check=True).stdout
    assert "1 frames" in said and "for 6400000 pixels" in said, said
    return command, float(re.search(r"([\d.]+) ms each", said)[1])


def drawing():
    took = {}
    for turn in range(RUNS):
        for level in LEVELS:
            for scene in SCENES:
                command, ms = whole(level, scene)
                took.setdefault((level, scene), (command, []))[1].append(ms)
    for (level, scene), (command, times) in took.items():
        if scene in ("controls", "dialog"):
            print(f"$ echo settle | {' '.join(command)}")
        print(f"{level} {scene}: {statistics.median(times):.2f} ms, from {min(times):.2f} to {max(times):.2f}")


def frames():
    """The board, where every row changes in each frame, or only one, and then with 10,000 rows."""
    took = {}
    for turn in range(RUNS):
        for scene, seconds in (("all", "5"), ("one", "5"), ("long", "5"), ("built", "0.2")):
            command = ["build/o3/board", "--scene", scene, "--scale", "2", "--bench", seconds]
            said = subprocess.run([*ON_OURS, *command], cwd=ROOT, capture_output=True, text=True, check=True).stdout
            each, layout, pixels = re.search(r"([\d.]+) ms each, ([\d.]+) for the view .* for (\d+) pixels", said).groups()
            took.setdefault((*command,), []).append((float(each), float(layout), int(pixels)))
    for command, times in took.items():
        show(command)
        each, layout, pixels = zip(*times)
        print(f"{statistics.median(each):.2f} ms a frame, from {min(each):.2f} to {max(each):.2f}, of which the view and the layout"
              f" are {statistics.median(layout):.2f}, for {statistics.median(pixels)} pixels")


def lowest(folder, *command):
    """The place and the color of the lowest pixel of the first frame that isn't background. Frames are sent from the top
    down, so the whole frame is there when this is."""
    subprocess.run([*command, "--script", "-", "--snap", str(folder / "frame.png")], cwd=ROOT, input="settle\n", text=True, check=True)
    rows = window_test.picture(folder / "frame.png")
    y = max(y for y, row in enumerate(rows) if row != rows[-1][:3] * (len(row) // 3))
    x = next(x for x in range(0, len(rows[y]), 3) if rows[y][x:x + 3] != rows[-1][:3])
    return x // 3, y, rows[y][x:x + 3]


def start(folder, *command, until=None):
    """Starts an app, and says how many ms it took until this pixel was on the display."""
    app = subprocess.Popen([*ON_OURS, *command], cwd=ROOT, env=os.environ | {"DISPLAY": window_test.DISPLAY})
    began = time.perf_counter()
    if not until:
        return app, None
    with open(folder / "Xvfb_screen0", "rb") as file:
        shown = mmap.mmap(file.fileno(), 0, prot=mmap.PROT_READ)
    head = [int.from_bytes(shown[i:i + 4], "big") for i in range(0, 100, 4)]
    x, y, color = until
    at = head[0] + head[19] * 12 + y * head[12] + x * 4
    while shown[at:at + 3] != color[::-1]:
        if time.perf_counter() - began > 10:
            sys.exit(f"{command[0]} doesn't show its first frame")
    return app, 1000 * (time.perf_counter() - began)


def stop(app):
    app.terminate()
    app.wait()
    time.sleep(0.2)


def memory(app):
    text = Path(f"/proc/{app.pid}/status").read_text()
    return int(re.search(r"VmRSS:\s*(\d+) kB", text)[1]) * 1.024 / 1000


def used(app):
    """The processor time of all its threads, in seconds."""
    fields = Path(f"/proc/{app.pid}/stat").read_text().rsplit(")", 1)[1].split()
    return (int(fields[11]) + int(fields[12])) / os.sysconf("SC_CLK_TCK")


def main():
    print("load average:", *Path("/proc/loadavg").read_text().split()[:3])
    os.sched_setaffinity(0, os.sched_getaffinity(0) - OURS - SERVER)
    frames()
    drawing()
    with tempfile.TemporaryDirectory(prefix="brille-window-") as folder:
        server = window_test.serve(Path(folder), "2560x2600")
        os.sched_setaffinity(server.pid, SERVER)
        try:
            command = ["build/o3/gallery", "--scale", "1"]
            show(command)
            pixel, times = lowest(Path(folder), *command), []
            for _ in range(RUNS):
                app, ms = start(Path(folder), *command, until=pixel)
                times.append(ms)
                stop(app)
            print(f"first frame after {statistics.median(times):.1f} ms, from {min(times):.1f} to {max(times):.1f}")
            for command in (command, ["build/o3/gallery", "--size", "1280x1300", "--scale", "2"]):
                show(command)
                app, _ = start(Path(folder), *command)
                time.sleep(3)
                print(f"{memory(app):.1f} MB")
                stop(app)
            for level in LEVELS:
                for scale in ("1", "2"):
                    command = [f"build/{level}/monitor", "--scale", scale]
                    show(command)
                    app, _ = start(Path(folder), *command)
                    time.sleep(5)
                    before = used(app)
                    time.sleep(20)
                    print(f"{5 * (used(app) - before):.0f}% of a core")
                    stop(app)
        finally:
            server.terminate()
            server.wait()
    print("load average:", *Path("/proc/loadavg").read_text().split()[:3])


if __name__ == "__main__":
    main()
