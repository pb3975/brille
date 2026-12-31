#!/usr/bin/env python3
"""Scrolls in real windows as fingers on a touchpad do, which Xvfb and xdotool can't.

It starts a Sway without a screen, and is a virtual pointer there. Through XWayland that becomes the valuators of XInput 2.
It needs Sway, XWayland, grim and xdotool, and build/dev/gallery.
"""

import os
import pathlib
import shutil
import signal
import socket
import struct
import subprocess
import sys
import tempfile
import time

from window_test import HOME, heard, picture

SIZE = (760, 300)
UP_DOWN, ACROSS = 0, 1


class Hand:
    """A pointer in the Wayland session, by the protocol wlr-virtual-pointer-unstable-v1."""

    # The numbers that this gives to the objects of the protocol. The first is always the display.
    SHELF, SYNC, MAKER, POINTER = 2, 3, 4, 5

    def __init__(self, path):
        self.link = socket.socket(socket.AF_UNIX)
        self.link.connect(path)
        self.send(1, 1, struct.pack("<I", self.SHELF))
        self.send(1, 0, struct.pack("<I", self.SYNC))
        data, wanted, number = b"", b"zwlr_virtual_pointer_manager_v1\0", None
        while True:
            while len(data) < 8 or len(data) < struct.unpack("<H", data[6:8])[0]:
                data += self.link.recv(65536)
            sender, _, length = struct.unpack("<IHH", data[:8])
            if sender == self.SHELF and data[16:].startswith(wanted):
                number = data[8:12]
            if sender == self.SYNC:
                break
            data = data[length:]
        self.send(self.SHELF, 0, number + struct.pack("<I", len(wanted)) + wanted + struct.pack("<II", 1, self.MAKER))
        self.send(self.MAKER, 0, struct.pack("<II", 0, self.POINTER))

    def send(self, to, request, data):
        self.link.sendall(struct.pack("<IHH", to, request, 8 + len(data)) + data)

    def finish(self):
        """Ends what belongs together, and leaves the app a moment."""
        self.send(self.POINTER, 4, b"")
        time.sleep(0.02)

    def now(self):
        return int(time.monotonic() * 1000) & 0xFFFFFFFF

    def move(self, x, y):
        self.send(self.POINTER, 1, struct.pack("<5I", self.now(), x, y, *SIZE))
        self.finish()

    def slide(self, way, by):
        """Two fingers move. XWayland makes one notch out of 10 of these."""
        self.send(self.POINTER, 5, struct.pack("<I", 1))
        self.send(self.POINTER, 3, struct.pack("<IIi", self.now(), way, round(by * 256)))
        self.finish()

    def turn(self, way, notches):
        self.send(self.POINTER, 5, struct.pack("<I", 0))
        self.send(self.POINTER, 7, struct.pack("<IIii", self.now(), way, notches * 15 * 256, notches))
        self.finish()


def told(name, is_right, why=""):
    print(f"ok      {name}" if is_right else f"FAILED  {name}: {why}")
    return is_right


def main():
    program = HOME / "build/dev/gallery"
    missing = [name for name in ("sway", "Xwayland", "grim", "xdotool") if not shutil.which(name)]
    if missing or not program.exists():
        sys.exit(f"this test needs {' and '.join(missing)}" if missing else "tools/build.sh examples/gallery comes first")
    subprocess.run(["tools/build.sh", "tools/probe"], cwd=HOME, check=True, stdout=subprocess.DEVNULL)
    folder = pathlib.Path(tempfile.mkdtemp(prefix="brille-touchpad-"))
    (folder / "config").write_text(f"xwayland force\noutput HEADLESS-1 resolution {SIZE[0]}x{SIZE[1]}\ndefault_border none\n"
                                   f"exec echo $DISPLAY $WAYLAND_DISPLAY > {folder}/ready\n")
    env = os.environ | {"XDG_RUNTIME_DIR": str(folder), "WLR_BACKENDS": "headless", "WLR_LIBINPUT_NO_DEVICES": "1", "WLR_RENDERER": "pixman"}
    env.pop("WAYLAND_DISPLAY", None)
    log = open(folder / "log", "w")
    sway, app = subprocess.Popen(["sway", "--unsupported-gpu", "-c", str(folder / "config")], env=env, stdout=log, stderr=log), None
    try:
        for _ in range(100):
            names = (folder / "ready").read_text().split() if (folder / "ready").exists() else []
            if names:
                break
            time.sleep(0.1)
        else:
            sys.exit("Sway doesn't start:\n" + (folder / "log").read_text())
        env |= {"DISPLAY": names[0], "WAYLAND_DISPLAY": names[1], "BRILLE_SCALE": "1"}

        def start(path, **more):
            app = subprocess.Popen([path], env=env, **more)
            for _ in range(100):
                if subprocess.run(["xdotool", "search", "--onlyvisible", "--name", path.name], env=env, capture_output=True).stdout:
                    break
                time.sleep(0.05)
            time.sleep(0.3)
            return app

        hand = Hand(str(folder / names[1]))
        app = start(HOME / "build/dev/probe", stdout=subprocess.PIPE, text=True)

        def hears(name, *wanted):
            got = heard(app, len(wanted))
            return told(name, got == [f"Wheel {turn}" for turn in wanted], f"it heard {got}")

        # Before the pointer is in the window, and that is told as well.
        hand.move(300, 200)
        hand.slide(UP_DOWN, 3)
        is_right = hears("parts of a notch, and the first of them", "0.00 18.00")
        hand.slide(UP_DOWN, -0.5)
        hand.slide(ACROSS, 2)
        hand.turn(UP_DOWN, 1)
        is_right &= hears("up, across, and a wheel", "0.00 -3.00", "12.00 0.00", "0.00 60.00")
        subprocess.run(["xdotool", "click", "5"], env=env, check=True)
        hand.slide(UP_DOWN, 1)
        is_right &= hears("another device in between", "0.00 60.00", "0.00 6.00")
        app.send_signal(signal.SIGSTOP)
        for _ in range(20):
            hand.slide(UP_DOWN, 1.5)
        hand.move(310, 210)
        app.send_signal(signal.SIGCONT)
        # How many of them are taken as one depends on how the server sends them.
        turns = []
        while sum(turns) < 180 and (line := heard(app, 1)[0]):
            turns.append(float(line.split()[2]))
        is_right &= told("many moves while the app is busy", sum(turns) == 180 and len(turns) < 10, f"it heard {turns}")
        # A second window comes beside it.
        app, beside = start(program), app
        hand.move(700, 200)
        for _ in range(5):
            hand.slide(UP_DOWN, 10)
        hand.move(200, 200)
        hand.slide(UP_DOWN, 2)
        app, beside = beside, app
        is_right &= hears("what was scrolled over another window", "0.00 12.00")
        app.kill()
        app.wait()
        app = beside
        # Back at the start, and in all of the room.
        hand.move(300, 200)
        hand.slide(UP_DOWN, -100)
        time.sleep(0.3)
        shown, steps = folder / "shown.png", ["move 300 200"]
        for name, act, by in (("the page is where the fingers are", lambda: hand.slide(UP_DOWN, 3), 18), ("and goes on", lambda: hand.slide(UP_DOWN, 3.5), 21),
                              ("a wheel takes its time", lambda: hand.turn(UP_DOWN, 1), 60)):
            act()
            # Two frames, and a spring takes ten times that.
            time.sleep(0.02)
            app.send_signal(signal.SIGSTOP)
            time.sleep(0.05)
            subprocess.run(["grim", str(shown)], env=env, check=True)
            app.send_signal(signal.SIGCONT)
            steps += [f"scroll 0 {by}", "settle"]
            subprocess.run([program, "--size", "{}x{}".format(*SIZE), "--script", "-", "--snap", str(folder / "want.png")],
                           input="\n".join(steps), text=True, check=True)
            is_there = picture(shown) == picture(folder / "want.png")
            is_right &= told(name, is_there == (by != 60), "it isn't there yet" if by != 60 else "it is there at once")
        time.sleep(0.5)
        subprocess.run(["grim", str(shown)], env=env, check=True)
        is_right &= told("and gets there", picture(shown) == picture(folder / "want.png"), "it looks different")
        sys.exit(not is_right)
    finally:
        if app:
            app.kill()
        sway.terminate()
        sway.wait()
        shutil.rmtree(folder)


if __name__ == "__main__":
    main()
