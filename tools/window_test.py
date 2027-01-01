#!/usr/bin/env python3
"""Drives the gallery in a real X11 window, and checks that it looks just as it does with no window.

It starts a private Xvfb, uses xdotool for the pointer and the keyboard, and compares each pixel of the window with a
headless run of the same steps. Both programs, and setxkbmap for the layouts of the keyboard, come from the PATH, or from
.toolchain/x11/root.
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
import threading
import time
import zlib

HOME = pathlib.Path(__file__).resolve().parent.parent
LOCAL = HOME / ".toolchain/x11/root/usr"
DISPLAY = None  # Set by `serve`.
WIDTH, HEIGHT = 760, 620

FIELD = [["mousemove", "300", "229"], ["click", "1"], ["key", "ctrl+a"]]
FIELD_HEADLESS = ["move 300 229", "down 300 229", "up 300 229", "key ctrl+a"]
LONG = "0123456789 \u00fc\u4e2d" * 20000
# As much of that as a field takes.
HELD = LONG.encode()[:1 << 16].decode()
# The numbers that these keys have on all PCs.
Q, E, CONTROL, A, SHIFT, ALT_GR = 24, 26, 37, 38, 50, 108

# Each step does the same to the window and to the headless run. A function is something that another app does meanwhile.
STEPS = [
    ("a click", [["mousemove", "335", "364"], ["click", "1"]], ["move 335 364", "down 335 364", "up 335 364"]),
    ("a drag", [["mousemove", "592", "416"], ["mousedown", "1"], ["mousemove", "500", "416"], ["mouseup", "1"]],
     ["move 592 416", "down 592 416", "move 500 416", "up 500 416"]),
    ("a drag that ends while the window is away", [["mousemove", "500", "416"], ["mousedown", "1"], ["mousemove", "560", "416"],
                                                  ["windowunmap", "--sync", "WINDOW"], ["mouseup", "1"], ["windowmap", "--sync", "WINDOW"],
                                                  ["windowfocus", "--sync", "WINDOW"], ["mousemove", "450", "416"]],
     ["move 500 416", "down 500 416", "move 560 416", "up 560 416", "move 450 416"]),
    ("another page", [["mousemove", "115", "75"], ["click", "1"]], ["move 115 75", "down 115 75", "up 115 75"]),
    ("typing", [["mousemove", "300", "229"], ["click", "1"], ["key", "ctrl+a"], ["type", "North-2 (x)"], ["key", "Tab"]],
     ["move 300 229", "down 300 229", "up 300 229", "key ctrl+a", "type North-2 (x)", "key Tab"]),
    ("the clipboard", [["key", "shift+Tab"], ["key", "ctrl+a"], ["key", "ctrl+c"], ["mousemove", "560", "185"],
                       ["click", "1"], ["key", "ctrl+v"], ["key", "Tab"]],
     ["key shift+Tab", "key ctrl+a", "key ctrl+c", "move 560 185", "down 560 185", "up 560 185", "paste North-2 (x)", "key Tab"]),
    # All of these keys are there before the app reads the first, and each has to wait for what the one before it does.
    ("keys in a burst", [["mousemove", "300", "229"], ["click", "1"],
                         ["key", "--delay", "0", "ctrl+a", "B", "ctrl+a", "ctrl+c", "End", "ctrl+v", "minus", "ctrl+v", "Tab"]],
     ["move 300 229", "down 300 229", "up 300 229", "key ctrl+a", "type B", "key ctrl+a", "key End", "paste B", "type -",
      "paste B", "key Tab"]),
    ("a paste in Latin-1", [lambda other: other.offer({"STRING": "caf\u00e9".encode("latin-1")}), *FIELD, ["key", "ctrl+v"], ["key", "Tab"]],
     [*FIELD_HEADLESS, "paste caf\u00e9", "key Tab"]),
    ("a paste in no known encoding", [lambda other: other.offer({"text/plain": "\u4e2d vague".encode()}), *FIELD, ["key", "ctrl+v"], ["key", "Tab"]],
     [*FIELD_HEADLESS, "paste \u4e2d vague", "key Tab"]),
    ("a paste from an app that doesn't tell its kinds", [
        lambda other: other.offer({"text/plain;charset=utf-8": "\u4e2d plain".encode()}, tells=False), *FIELD, ["key", "ctrl+v"], ["key", "Tab"]],
     [*FIELD_HEADLESS, "paste \u4e2d plain", "key Tab"]),
    # The keys after a paste wait for all of it.
    ("a long paste, and keys right after it", [
        lambda other: other.offer({"UTF8_STRING": LONG.encode()}, wait=0.1), *FIELD, ["key", "--delay", "0", "ctrl+v", "x", "Tab"]],
     [*FIELD_HEADLESS, "paste " + LONG, "type x", "key Tab"]),
    ("a copy, for another app and for itself", [
        *FIELD, ["key", "ctrl+c"], ["key", "Delete"], lambda other: other.expect("UTF8_STRING", (HELD + "x").encode()),
        lambda other: other.expect("STRING", (HELD + "x").encode("latin-1", "replace")), ["key", "ctrl+v"], ["key", "Tab"]],
     [*FIELD_HEADLESS, "paste " + HELD, "key Tab"]),
    # The click puts the caret before the text that was pasted.
    ("a click right after a paste", [
        lambda other: other.offer({"UTF8_STRING": b"later"}, wait=0.5), *FIELD, ["key", "ctrl+v"], ["mousemove", "54", "229"], ["click", "1"],
        ["type", "x"], ["key", "Tab"]],
     [*FIELD_HEADLESS, "paste later", "move 54 229", "down 54 229", "up 54 229", "type x", "key Tab"]),
    # The notice about the rest stays without the key after it, and goes with the next step.
    ("a notice that a paste was too long", [
        lambda other: other.offer({"UTF8_STRING": LONG.encode()}), *FIELD, ["key", "ctrl+v"]],
     [*FIELD_HEADLESS, "paste " + LONG, "includes The rest was left out."]),
    ("the clipboard with Insert and Delete", [
        *FIELD, ["type", "ab"], ["key", "ctrl+a", "ctrl+Insert", "End", "shift+Insert"], ["key", "ctrl+a", "shift+Delete"],
        ["key", "shift+Insert", "shift+Insert"], ["key", "Tab"]],
     [*FIELD_HEADLESS, "type abababab", "key Tab"]),
    # The window is busy when its copy is asked for, and another app is quicker.
    ("a copy that comes too late", [
        lambda other: other.offer({"UTF8_STRING": b"older"}), *FIELD, lambda other: other.app.send_signal(signal.SIGSTOP), ["key", "ctrl+c"], lambda other: other.offer({"UTF8_STRING": b"newer"}),
        lambda other: other.app.send_signal(signal.SIGCONT), ["key", "ctrl+v"], ["key", "Tab"]],
     [*FIELD_HEADLESS, "paste newer", "key Tab"]),
    ("a paste that never comes", [lambda other: other.offer(None), *FIELD, ["key", "--delay", "0", "ctrl+v", "y", "Tab"]],
     [*FIELD_HEADLESS, "type y", "key Tab"]),
    # However often it is asked for, the keys wait three seconds in all.
    ("many pastes that never come", [lambda other: other.offer(None), *FIELD, ["key", "--delay", "0", *["ctrl+v"] * 20, "z", "Tab"]],
     [*FIELD_HEADLESS, "type z", "key Tab"]),
    ("a second paste before the first has come", [
        lambda other: other.offer({"UTF8_STRING": b"both"}, busy=1.4), *FIELD, ["key", "--delay", "0", "ctrl+v", "ctrl+v", "y", "Tab"]],
     [*FIELD_HEADLESS, "paste both", "type y", "key Tab"]),
    # Four seconds in all, but none of the texts takes long.
    ("many pastes that each take a while", [
        lambda other: other.offer({"UTF8_STRING": b"slow"}, wait=0.4), *FIELD, ["key", "--delay", "0", *["ctrl+v"] * 5, "y", "Tab"]],
     [*FIELD_HEADLESS, "type slowslowslowslowslowy", "key Tab"]),
    # The keys don't wait that long, and the text still gets to the field that it was meant for.
    ("a paste that comes late", [lambda other: other.offer({"UTF8_STRING": b"late"}, wait=1.1), *FIELD, ["key", "--delay", "0", "ctrl+v", "y", "Tab"]],
     [*FIELD_HEADLESS, "type y", "paste late", "key Tab"]),
    ("a paste while another one is still on its way", [
        lambda other: other.offer({"UTF8_STRING": LONG.encode()}, wait=0.7), *FIELD, ["key", "ctrl+v"], lambda other: time.sleep(3.2),
        lambda other: other.offer({"UTF8_STRING": LONG[::-1].encode()}, wait=0.1), ["key", "ctrl+v"], ["key", "Tab"]],
     [*FIELD_HEADLESS, "paste " + LONG[::-1], "key Tab"]),
    # Nothing is drawn meanwhile, and all of it is there afterwards.
    ("keys while the window is covered", [
        *FIELD, lambda other: other.cover(), ["type", "covered"], ["key", "Tab"], lambda other: other.uncover()],
     [*FIELD_HEADLESS, "type covered", "key Tab"]),
    ("keys while the window is minimized", [
        *FIELD, lambda other: other.hide("_NET_WM_STATE_HIDDEN"), ["type", "minimized"], ["key", "Tab"], lambda other: other.hide()],
     [*FIELD_HEADLESS, "type minimized", "key Tab"]),
    # That key is the window manager's, whatever comes with it.
    ("keys with Super", [*FIELD, ["key", "super+e"], ["key", "super+Delete"], ["type", "z"], ["key", "Tab"]],
     [*FIELD_HEADLESS, "type z", "key Tab"]),
    # The keys of A, E and Q on an American keyboard, alone and with the one to the right of the space bar.
    ("three keyboard layouts", [
        lambda other: run("setxkbmap", "us,de,fr"), *FIELD, lambda other: other.press(0, A, E, Q), lambda other: other.press(1, A, E, Q),
        lambda other: other.press(1, A, E, Q, held=ALT_GR), lambda other: other.press(2, A, E, Q), lambda other: other.press(2, A, E, Q, held=ALT_GR),
        lambda other: other.press(2, A, E, Q, held=SHIFT), lambda other: other.press(0), lambda other: run("setxkbmap", "us"), ["key", "Tab"]],
     [*FIELD_HEADLESS, "type aeqaeq\u00e6\u20ac@qea@\u20ac\u00e6QEA", "key Tab"]),
    # Ctrl+A takes all but the last three letters, though its key is an \u0444 or an \u03b1 there.
    ("a shortcut in a third layout", [
        lambda other: run("setxkbmap", "us,gr,ru"), *FIELD, lambda other: other.press(2, E), lambda other: other.press(2, A, held=CONTROL),
        lambda other: other.press(1, A, E), lambda other: other.press(1, E, held=ALT_GR), lambda other: other.press(1, A, held=CONTROL),
        lambda other: other.press(2, A, E, Q), lambda other: other.press(0), lambda other: run("setxkbmap", "us"), ["key", "Tab"]],
     [*FIELD_HEADLESS, "type \u0444\u0443\u0439", "key Tab"]),
    # What was typed waits for the paste, and is still in the layout that it was typed in.
    ("another layout while keys wait for a paste", [
        lambda other: other.offer({"UTF8_STRING": b"later"}, wait=0.4), *FIELD, ["key", "ctrl+v"], lambda other: other.press(0, A, Q),
        lambda other: run("setxkbmap", "fr"), lambda other: time.sleep(1.2), lambda other: run("setxkbmap", "us"), ["key", "Tab"]],
     [*FIELD_HEADLESS, "paste later", "type aq", "key Tab"]),
    ("keys while the window is on another workspace", [
        *FIELD, lambda other: other.iconify(True), ["type", "elsewhere"], ["key", "Tab"], lambda other: other.iconify(False)],
     [*FIELD_HEADLESS, "type elsewhere", "key Tab"]),
    ("an app that asks for pastes to do harm", [*FIELD, ["key", "ctrl+c"], lambda other: other.ask_for_harm(), ["type", "z"], ["key", "Tab"]],
     [*FIELD_HEADLESS, "type z", "key Tab"]),
]


def tool(name):
    path = shutil.which(name)
    if path:
        return [path], {}
    local = LOCAL / "bin" / name
    if name == "Xvfb":
        local = LOCAL / "bin/Xvfb-local"
    if not local.exists():
        sys.exit(f"this test needs {name}")
    return [str(local)], {"LD_LIBRARY_PATH": str(LOCAL / "lib/x86_64-linux-gnu")}


def run(name, *arguments, check=True):
    command, extra = tool(name)
    done = subprocess.run(command + list(arguments), env=os.environ | extra | {"DISPLAY": DISPLAY}, capture_output=True, text=True)
    if check and done.returncode:
        sys.exit(f"{name} {' '.join(arguments)}: {done.stderr}")
    return done.stdout.strip()


def screen(path, width=WIDTH, height=HEIGHT):
    """The window's pixels, as rows of RGB bytes, from Xvfb's framebuffer."""
    data = path.read_bytes()
    head = struct.unpack(">25I", data[:100])
    start, stride = head[0] + head[19] * 12, head[12]
    rows = []
    for y in range(height):
        row = data[start + y * stride:start + y * stride + width * 4]
        rgb = bytearray(width * 3)
        rgb[0::3], rgb[1::3], rgb[2::3] = row[2::4], row[1::4], row[0::4]
        rows.append(bytes(rgb))
    return rows


def picture(path):
    """The rows of a PNG that Brille wrote."""
    data, at, packed = path.read_bytes(), 8, b""
    while at < len(data):
        length, kind = struct.unpack(">I4s", data[at:at + 8])
        if kind == b"IHDR":
            width, height, depth, color = struct.unpack(">IIBB", data[at + 8:at + 18])
            size = {2: 3, 6: 4}[color]
        if kind == b"IDAT":
            packed += data[at + 8:at + 8 + length]
        at += length + 12
    raw, rows, above, stride = zlib.decompress(packed), [], None, width * size
    above = bytearray(stride)
    for y in range(height):
        kind, line = raw[y * (stride + 1)], bytearray(raw[y * (stride + 1) + 1:(y + 1) * (stride + 1)])
        for x in range(stride):
            a, b, c = line[x - size] if x >= size else 0, above[x], above[x - size] if x >= size else 0
            if kind == 1:
                line[x] = line[x] + a & 255
            elif kind == 2:
                line[x] = line[x] + b & 255
            elif kind == 3:
                line[x] = line[x] + (a + b) // 2 & 255
            elif kind == 4:
                p = a + b - c
                near = min((abs(p - a), 0, a), (abs(p - b), 1, b), (abs(p - c), 2, c))[2]
                line[x] = line[x] + near & 255
        above = line
        rows.append(bytes(line) if size == 3 else bytes(v for i, v in enumerate(line) if i % 4 != 3))
    return rows


def save(path, rows):
    """Writes rows of RGB bytes as a PNG."""
    def chunk(kind, data):
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))
    head = struct.pack(">IIBBBBB", len(rows[0]) // 3, len(rows), 8, 2, 0, 0, 0)
    body = zlib.compress(b"".join(b"\0" + row for row in rows))
    path.write_bytes(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", head) + chunk(b"IDAT", body) + chunk(b"IEND", b""))


class Other(threading.Thread):
    """Another app on the display. It can have the clipboard, ask for it, and ask a window to close as a window manager would."""

    def __init__(self):
        super().__init__(daemon=True)
        self.link = socket.socket(socket.AF_UNIX)
        self.link.connect(f"/tmp/.X11-unix/X{DISPLAY[1:]}")
        self.link.sendall(struct.pack("<BxHHHHxx", 0x6C, 11, 0, 0, 0))
        setup = self.take(struct.unpack("<6xH", self.take(8))[0] * 4)
        (first,), (vendor,) = struct.unpack("<I", setup[4:8]), struct.unpack("<H", setup[16:18])
        screen = 32 + (vendor + 3) // 4 * 4 + setup[21] * 8
        self.root, self.window, self.events, self.sent, self.names = struct.unpack("<I", setup[screen:screen + 4])[0], first, [], 0, {}
        # One pixel that is never shown, and tells when its properties change.
        self.send(1, 0, struct.pack("<IIhhHHHHIII", self.window, self.root, 0, 0, 1, 1, 0, 0, 0, 0x800, 0x400000))

    def take(self, size):
        data = b""
        while len(data) < size:
            data += self.link.recv(size - len(data))
        return data

    def send(self, opcode, detail, data):
        data += bytes(-len(data) % 4)
        self.link.sendall(struct.pack("<BBH", opcode, detail, 1 + len(data) // 4) + data)
        self.sent = self.sent + 1 & 0xFFFF

    def packet(self):
        head = self.take(32)
        return head + self.take(struct.unpack("<I", head[4:8])[0] * 4) if head[0] == 1 else head

    def ask(self, opcode, detail, data):
        self.send(opcode, detail, data)
        while True:
            packet = self.packet()
            if packet[0] > 1:
                self.events.append(packet)
            elif struct.unpack("<H", packet[2:4])[0] == self.sent:
                return packet

    def atom(self, name):
        if name not in self.names:
            self.names[name] = struct.unpack("<I", self.ask(16, 0, struct.pack("<Hxx", len(name)) + name.encode())[8:12])[0]
        return self.names[name]

    def event(self, kind):
        """Waits for the next event of a kind, and gives the numbers in it."""
        while True:
            packet = self.events.pop(0) if self.events else self.packet()
            if packet[0] & 0x7F == kind:
                return struct.unpack("<7I", packet[4:])

    def change(self, window, name, kind, size, data):
        self.send(18, 0, struct.pack("<IIIBxxxI", window, name, kind, size, len(data) * 8 // size) + data)

    def offer(self, texts, tells=True, wait=0.0, busy=0.0):
        """Has the clipboard from now on, with these texts by their kinds. With None it never answers. It waits before each
        answer, and is busy before the first."""
        app = Other()
        app.texts, app.tells, app.wait, app.busy = texts, tells, wait, busy
        app.send(22, 0, struct.pack("<III", app.window, app.atom("CLIPBOARD"), 0))
        # An answer to a last question shows that the server has read all of it.
        app.atom("sent")
        app.start()

    def run(self):
        while True:
            when, _, window, selection, kind, name, _ = self.event(30)
            if self.texts is None:
                continue
            texts = {self.atom(name): text for name, text in self.texts.items()}
            text = texts.get(kind)
            time.sleep(self.busy + self.wait)
            self.busy = 0
            if kind == self.atom("TARGETS") and self.tells:
                self.change(window, name, 4, 32, struct.pack(f"<{len(texts)}I", *texts))
            elif text is None:
                name = 0
            elif len(text) < 100000:
                self.change(window, name, kind, 8, text)
            else:
                self.send(2, 0, struct.pack("<III", window, 0x800, 0x400000))
                self.change(window, name, self.atom("INCR"), 32, struct.pack("<I", len(text)))
            self.send(25, 0, struct.pack("<II", window, 0) + struct.pack("<BBH5I8x", 31, 0, 0, when, window, selection, kind, name))
            for at in range(0, len(text) + 100000, 100000) if name and text and len(text) >= 100000 else []:
                while True:
                    changed, what, _, state, *_ = self.event(28)
                    if (changed, what, state & 1) == (window, name, 1):
                        break
                time.sleep(self.wait)
                self.change(window, name, kind, 8, text[at:at + 100000])

    def read(self, kind):
        """What the clipboard has of a kind, or None."""
        wanted, place, incr = self.atom(kind), self.atom("TEST"), self.atom("INCR")
        take = lambda: self.ask(20, 1, struct.pack("<IIIII", self.window, place, 0, 0, 1 << 22))
        self.send(24, 0, struct.pack("<5I", self.window, self.atom("CLIPBOARD"), wanted, place, 0))
        if self.event(31)[4] == 0:
            return None
        got = take()
        found, _, length = struct.unpack("<III", got[8:20])
        if found != incr:
            return got[32:32 + length]
        text = b""
        while True:
            # Only what is new, not what was deleted.
            if self.event(28)[3] & 1 == 0:
                got = take()
                found, _, length = struct.unpack("<III", got[8:20])
                if found and not length:
                    return text
                text += got[32:32 + length]

    def expect(self, kind, text):
        end = time.monotonic() + 5
        while (got := self.read(kind)) != text:
            if time.monotonic() > end:
                sys.exit(f"the clipboard has {got and len(got)} bytes as {kind}, and not {len(text)}")
            time.sleep(0.05)

    def press(self, layout, *keys, held=None):
        """Presses keys by their numbers, with this one of the layouts on, and maybe with another key held."""
        xkeyboard, test = (self.ask(98, 0, struct.pack("<Hxx", len(name)) + name)[9] for name in (b"XKEYBOARD", b"XTEST"))
        self.ask(xkeyboard, 0, struct.pack("<HH", 1, 0))
        self.send(xkeyboard, 5, struct.pack("<HBBBBBBxBH", 0x100, 0, 0, 1, layout, 0, 0, 0, 0))
        presses = [(kind, key) for key in keys for kind in (2, 3)]
        for kind, key in [(2, held), *presses, (3, held)] if held else presses:
            self.send(test, 2, struct.pack("<BB30x", kind, key))
        self.atom("sent")

    def cover(self):
        self.lid = self.window + 1
        # Placed by hand, in front of all.
        self.send(1, 0, struct.pack("<IIhhHHHHIII", self.lid, self.root, 0, 0, 1000, 700, 0, 0, 0, 0x200, 1))
        self.send(8, 0, struct.pack("<I", self.lid))
        self.atom("sent")

    def uncover(self):
        self.send(4, 0, struct.pack("<I", self.lid))
        self.atom("sent")

    def hide(self, *states):
        """Says that the window is minimized, or that it no longer is."""
        if not states:
            self.end_watch()
        for window in gallery():
            self.change(window, self.atom("_NET_WM_STATE"), 4, 32, struct.pack(f"<{len(states)}I", *map(self.atom, states)))
        if states:
            self.start_watch()

    def iconify(self, is_iconic):
        """The older way to say the same."""
        if not is_iconic:
            self.end_watch()
        for window in gallery():
            self.change(window, self.atom("WM_STATE"), self.atom("WM_STATE"), 32, struct.pack("<II", 3 if is_iconic else 1, 0))
        if is_iconic:
            self.start_watch()

    def start_watch(self):
        self.atom("sent")
        time.sleep(0.2)
        self.seen = self.shown.read_bytes()

    def end_watch(self):
        # Longer than a caret stays the same.
        time.sleep(0.6)
        if self.shown.read_bytes() != self.seen:
            sys.exit("the window drew while the window manager said that nothing of it can be seen")

    def ask_for_harm(self):
        """Says that the window itself and the root ask for the clipboard, that the window lost it, and that it is huge."""
        clipboard, name = self.atom("CLIPBOARD"), self.atom("WM_NAME")
        for window in gallery():
            for asks in (window, self.root, 0, 0xFFFFFFFF):
                event = struct.pack("<BBH6I4x", 30, 0, 0, 0, window, asks, clipboard, self.atom("UTF8_STRING"), name)
                self.send(25, 0, struct.pack("<II", window, 0) + event)
            self.send(25, 0, struct.pack("<II", window, 0) + struct.pack("<BBH3I16x", 29, 0, 0, 0, window, clipboard))
            size = struct.pack("<BBHIIIhhHHHBx4x", 22, 0, 0, window, window, 0, 0, 0, 65535, 65535, 0, 0)
            self.send(25, 0, struct.pack("<II", window, 0) + size)
        self.atom("sent")

    def set_monitors(self, *monitors):
        """Has these from now on, each with its place from the left, its width and its height. The root hears of that."""
        randr = self.ask(98, 0, struct.pack("<Hxx", 5) + b"RANDR")[9]
        self.ask(randr, 0, struct.pack("<II", 1, 5))
        outputs = self.ask(randr, 25, struct.pack("<I", self.root))
        crtcs, = struct.unpack("<H", outputs[16:18])
        for i in range(2):
            self.send(randr, 44, struct.pack("<II", self.root, self.atom(f"monitor {i}")))
        for i, (x, width, height) in enumerate(monitors):
            # The only output belongs to the first.
            own = b"" if i else outputs[32 + crtcs * 4:][:4]
            size = struct.pack("<IBBHhhHHII", self.atom(f"monitor {i}"), 0, 0, len(own) // 4, x, 0, width, height, 100, 100)
            self.send(randr, 43, struct.pack("<I", self.root) + size + own)
        self.atom("sent")

    def divide(self):
        """Makes the screen two monitors side by side, and puts a panel of 100 pixels at the top."""
        self.set_monitors((0, 500, 700), (500, 500, 700))
        self.change(self.root, self.atom("_NET_WORKAREA"), 6, 32, struct.pack("<8I", 0, 0, 1, 1, 0, 100, 1000, 600))
        self.change(self.root, self.atom("_NET_CURRENT_DESKTOP"), 6, 32, struct.pack("<I", 1))
        self.atom("sent")

    def pointer(self):
        """The pointer's width and height, the pixel that points, and all pixels."""
        fixes = self.ask(98, 0, struct.pack("<Hxx", 6) + b"XFIXES")[9]
        self.ask(fixes, 0, struct.pack("<II", 4, 0))
        got = self.ask(fixes, 4, b"")
        return struct.unpack("<4H", got[12:20]), got[32:]

    def property(self, window, name):
        got = self.ask(20, 0, struct.pack("<IIIII", window, self.atom(name), 0, 0, 1 << 16))
        return got[32:32 + struct.unpack("<I", got[16:20])[0] * (got[1] // 8)]

    def check_who(self):
        """Whether the window says whose it is, and that it still answers."""
        window, = gallery()
        # From now on, the window manager's messages come here.
        self.send(2, 0, struct.pack("<III", self.root, 0x800, 0x80000))
        self.send_message(window, "_NET_WM_PING", 7, window)
        answer = self.event(33)
        return (self.property(window, "_NET_WM_PID") == struct.pack("<I", self.app.pid)
                and self.property(window, "WM_CLIENT_MACHINE") == socket.gethostname().encode()
                and self.property(window, "_NET_WM_ICON")[:8] == struct.pack("<2I", 16, 16)
                and self.property(window, "_NET_WM_WINDOW_TYPE") == struct.pack("<I", self.atom("_NET_WM_WINDOW_TYPE_NORMAL"))
                and answer[:5] == (self.root, self.atom("WM_PROTOCOLS"), self.atom("_NET_WM_PING"), 7, window))

    def send_message(self, window, name, *numbers):
        """What a window manager says to a window."""
        numbers = struct.pack("<5I", self.atom(name), *numbers, *[0] * (4 - len(numbers)))
        self.send(25, 0, struct.pack("<II", window, 0) + struct.pack("<BBHII", 33, 32, 0, window, self.atom("WM_PROTOCOLS")) + numbers)

    def enlarge(self):
        """Gives the desktop a scale of 1.25, for which it resizes the window itself first, as some do."""
        for window in gallery():
            self.send(12, 0, struct.pack("<IHxxII", window, 4 | 8, 950, 775))
        self.change(self.root, self.atom("RESOURCE_MANAGER"), 31, 8, b"Xft.dpi:\t120\n")
        self.atom("sent")

    def set_dots(self, dots):
        """Says how large things are as COSMIC does, by XSETTINGS alone. `dots` is a number for each inch, or any bytes."""
        if isinstance(dots, int):
            setting = lambda name, number: struct.pack("<BxH", 0, len(name)) + name + bytes(-len(name) % 4) + struct.pack("<Ii", 1, number)
            dots = struct.pack("<BxxxII", 0, 1, 2) + setting(b"Gdk/WindowScalingFactor", 1) + setting(b"Xft/DPI", dots * 1024)
        name = self.atom("_XSETTINGS_SETTINGS")
        self.change(self.window, name, name, 8, dots)
        self.atom("sent")

    def tell_dots(self, dots):
        """Starts to do so, and says that to all."""
        self.set_dots(dots)
        self.name_settings(self.window)

    def name_settings(self, window):
        """Says that the desktop's settings are in this window, which can be anyone's."""
        self.send(22, 0, struct.pack("<III", window, self.atom("_XSETTINGS_S0"), 0))
        self.tell_root("MANAGER", 0, self.atom("_XSETTINGS_S0"), window)

    def tell_root(self, name, *numbers):
        """Sends a message to the root, for those that want to hear what happens to it."""
        numbers = struct.pack("<5I", *numbers, *[0] * (5 - len(numbers)))
        self.send(25, 0, struct.pack("<II", self.root, 0x20000) + struct.pack("<BBHII", 33, 32, 0, self.root, self.atom(name)) + numbers)
        self.atom("sent")

    def close(self, title="Gallery"):
        """Asks the window to close."""
        for window in gallery(title):
            self.send_message(window, "WM_DELETE_WINDOW")
        # An answer to a last question shows that the server has read all of it.
        self.atom("sent")


class Relay(threading.Thread):
    """A display that passes everything on to the real one, but for what an app says or hears of Present."""

    def __init__(self, has_present):
        super().__init__(daemon=True)
        self.number = 1000 + int(DISPLAY[1:])
        while True:
            try:
                self.socket = socket.socket(socket.AF_UNIX)
                self.path = f"/tmp/.X11-unix/X{self.number}"
                self.socket.bind(self.path)
                break
            except OSError:
                self.number += 1
        self.socket.listen()
        self.has_present, self.holds = has_present, False
        self.start()

    def run(self):
        app, _ = self.socket.accept()
        os.unlink(self.path)
        server = socket.socket(socket.AF_UNIX)
        server.connect(f"/tmp/.X11-unix/X{DISPLAY[1:]}")
        threading.Thread(target=self.ask, args=(app, server), daemon=True).start()
        take = lambda size: server.recv(size, socket.MSG_WAITALL)
        try:
            head = take(8)
            app.sendall(head + take(struct.unpack("<6xH", head)[0] * 4))
            while packet := take(32):
                more = struct.unpack("<4xI", packet[:8])[0] * 4 if packet[0] in (1, 35) else 0
                packet += take(more) if more else b""
                # XInput 2 sends events of this kind too, but none of this length.
                is_shown = packet[0] == 35 and len(packet) == 40
                if not is_shown or not self.holds:
                    app.sendall(packet)
        except OSError:
            pass

    def ask(self, app, server):
        try:
            while asked := app.recv(1 << 16):
                server.sendall(asked if self.has_present else asked.replace(b"\x07\0\0\0Present", b"\x07\0\0\0Absent!"))
        except OSError:
            pass
        server.close()


class Hyprland(threading.Thread):
    """Listens where Hyprland does, and answers as it would with a monitor of scale 2 that has the focus, and beside it one of
    scale 1. It can also hang: then it lets nobody connect, never answers, or gives a byte now and then."""

    QUESTION = b"[[BATCH]]j/getoption xwayland:force_zero_scaling;j/monitors;j/clients"

    def __init__(self, folder, manner):
        super().__init__(daemon=True)
        place = folder / "hypr/test"
        place.mkdir(parents=True)
        # The process whose window is on the second monitor.
        self.second, self.asked = None, 0
        self.manner, self.socket, self.kept = manner, socket.socket(socket.AF_UNIX), []
        self.socket.bind(str(place / ".socket.sock"))
        self.socket.listen(0 if manner == "full" else 8)
        if manner == "full":
            # The one that still has room to wait.
            self.kept.append(socket.socket(socket.AF_UNIX))
            self.kept[0].connect(self.socket.getsockname())
        else:
            self.start()

    def answer(self):
        monitors = [f'{{\n    "id": {number},\n    "name": "eDP-{number}",\n    "scale": {scale},\n    "transform": 0,\n    "focused": {focus}\n}}'
                    for number, scale, focus in ((0, "2.00", "true"), (1, "1.00", "false"))]
        windows = [f'{{\n    "monitor": 1,\n    "title": "Gallery",\n    "pid": {self.second},\n    "xwayland": true\n}}'] if self.second else []
        lists = "".join(f"[{','.join(items)}]\n\n\n" for items in (monitors, windows))
        return ('{"option": "xwayland:force_zero_scaling", "bool": true, "set": true }\n\n\n' + lists).encode()

    def run(self):
        while True:
            link, _ = self.socket.accept()
            self.kept.append(link)
            question = link.recv(1000)
            self.asked += 1
            if self.manner == "silent" or question != self.QUESTION:
                continue
            try:
                for byte in self.answer() if self.manner == "slow" else []:
                    link.sendall(bytes([byte]))
                    time.sleep(0.3)
                link.sendall(self.answer())
            except OSError:
                pass
            link.close()


def write_theme(folder):
    """A cursor theme with a square arrow in three sizes, and with a pipe under the name that is tried first."""
    (folder / "test/cursors").mkdir(parents=True)
    os.mkfifo(folder / "test/cursors/default")
    parts, pictures = b"", b""
    for size in (10, 20, 40):
        parts += struct.pack("<III", 0xFFFD0002, size, 52 + len(pictures))
        pictures += struct.pack("<9I", 36, 0xFFFD0002, size, 1, size, size, 3, 4, 0) + bytes([size, 0, 0, 255]) * size * size
    (folder / "test/cursors/left_ptr").write_bytes(b"Xcur" + struct.pack("<III", 16, 1, 3) + parts + pictures)


def gallery(title="Gallery"):
    return [int(window) for window in run("xdotool", "search", "--name", title).split()]


def opened(title):
    """The window with this title, once it is there."""
    for _ in range(100):
        found = run("xdotool", "search", "--onlyvisible", "--name", title, check=False).split()
        if found:
            return found[0]
        time.sleep(0.05)
    sys.exit(f"{title} doesn't open a window")


def has_size(name, window, size):
    """Whether the window comes to have this size."""
    for _ in range(60):
        got = run("xdotool", "getwindowgeometry", window).split()[-1]
        if got == size:
            break
        time.sleep(0.05)
    print(f"ok      {name}" if got == size else f"FAILED  {name}: it is {got}, and not {size}")
    return got == size


def serve(folder, size):
    """Starts a private display, which writes what it shows to `folder`. The server itself picks a number that is free."""
    global DISPLAY
    command, extra = tool("Xvfb")
    # The patched local copy looks for xkbcomp in the folder that it runs in.
    where = LOCAL / "bin" if extra else HOME
    number, theirs = os.pipe()
    server = subprocess.Popen(command + ["-displayfd", str(theirs), "-screen", "0", f"{size}x24", "-nolisten", "tcp", "-fbdir", str(folder)],
                              cwd=where, env=os.environ | extra, stderr=subprocess.DEVNULL, pass_fds=[theirs])
    os.close(theirs)
    with open(number) as answer:
        line = answer.readline().strip()
    if not line:
        sys.exit("Xvfb didn't start")
    DISPLAY = f":{line}"
    return server


def without_new_pointer():
    """Passes on the private display, but hides XInput 2 from whoever connects, for the core protocol's pointer. It gives the
    name of that display. The server itself can't do without the extension."""
    door = socket.create_server(("127.0.0.1", 0))

    def pass_on(source, target):
        while data := source.recv(1 << 16):
            target.sendall(data.replace(b"XInputExtension", b"XInputForgotten"))
        target.shutdown(socket.SHUT_WR)

    def run():
        app, _ = door.accept()
        server = socket.socket(socket.AF_UNIX)
        server.connect(f"/tmp/.X11-unix/X{DISPLAY[1:]}")
        threading.Thread(target=pass_on, args=(server, app), daemon=True).start()
        pass_on(app, server)

    threading.Thread(target=run, daemon=True).start()
    return f"127.0.0.1:{door.getsockname()[1] - 6000}"


def heard(window, count):
    """The next lines that the probe prints. If they don't come, it is ended, and they are empty."""
    guard = threading.Timer(5, window.kill)
    guard.start()
    lines = [window.stdout.readline().strip() for _ in range(count)]
    guard.cancel()
    return lines


def hears_pointer(name, window):
    """Whether the probe hears the buttons and the wheel, however these come."""
    for step in (["mousemove", "100", "50"], ["mousedown", "1"], ["mousemove", "110", "70"], ["mouseup", "1"], ["click", "3"], ["click", "5"],
                 ["click", "4"], ["click", "7"], ["keydown", "shift"], ["click", "5"], ["keyup", "shift"], ["mousemove", "900", "660"]):
        run("xdotool", *step)
        time.sleep(0.03)
    wanted = ["Down Left 100.5 50.5", "Move Left 110.5 70.5", "Up Left 110.5 70.5", "Down Right 110.5 70.5", "Up Right 110.5 70.5",
              "Wheel 0.00 60.00", "Wheel 0.00 -60.00", "Wheel 60.00 0.00", "Wheel 60.00 0.00"]
    got = heard(window, len(wanted))
    print(f"ok      {name}" if got == wanted else f"FAILED  {name}: it heard {got}")
    return got == wanted


def same(name, folder, want):
    """Whether the window comes to look like this."""
    for _ in range(100):
        got = screen(folder / "Xvfb_screen0", len(want[0]) // 3, len(want))
        if got == want:
            break
        time.sleep(0.05)
    wrong = [y for y in range(len(want)) if got[y] != want[y]]
    if wrong:
        out = HOME / "build/window-test"
        out.mkdir(parents=True, exist_ok=True)
        save(out / f"{name}, window.png", got)
        save(out / f"{name}, headless.png", want)
    print(f"{'ok     ' if not wrong else 'FAILED '} {name}" + (f": rows {wrong[0]} to {wrong[-1]} differ" if wrong else ""))
    return not wrong


def is_awake(name, other, window):
    """Whether a key still changes what the window shows."""
    run("xdotool", "windowfocus", "--sync", window)
    # What else changes there has to end first.
    before = None
    while before != (before := other.shown.read_bytes()):
        time.sleep(0.5)
    run("xdotool", "key", "Tab")
    end = time.monotonic() + 3
    while not (is_right := other.shown.read_bytes() != before) and time.monotonic() < end:
        time.sleep(0.05)
    print(f"{'ok     ' if is_right else 'FAILED '} {name}")
    return is_right


def follows_xsettings(program, env, other):
    """Whether a window has the scale that only XSETTINGS tells, from the start and when that changes."""
    # So long that what comes next has nothing to do with the last change.
    rest = lambda: time.sleep(1.2)
    desktop = Other()
    desktop.tell_dots(120)
    window = subprocess.Popen([program], env=env)
    shown = opened("Gallery")

    def resize(*size):
        desktop.send(12, 0, struct.pack("<IHxxII", int(shown), 4 | 8, *size))
        desktop.atom("sent")

    # A new window leaves some of the screen, and none is higher than that.
    is_right = has_size("the scale of XSETTINGS", shown, "853x579")
    desktop.set_dots(96)
    is_right &= has_size("another scale of XSETTINGS", shown, "760x620")
    desktop.set_dots(120)
    is_right &= has_size("the first one again", shown, "950x650")
    # COSMIC makes windows larger by itself as soon as it has told the scale, which must not count twice.
    desktop.set_dots(96)
    resize(761, 612)
    rest()
    desktop.set_dots(120)
    is_right &= has_size("a desktop that resizes windows after it told its scale", shown, "950x650")
    # It does so too from 110% to 100%, which are the same for the window.
    rest()
    desktop.set_dots(106)
    is_right &= has_size("a scale between two quarters", shown, "760x620")
    rest()
    desktop.set_dots(96)
    resize(691, 564)
    is_right &= has_size("a change of the scale that is too small for the window", shown, "760x620")

    # With more than one monitor, they get their new sizes only after that.
    desktop.set_monitors((0, 1000, 500))
    rest()
    desktop.set_dots(120)
    is_right &= has_size("a scale for which a monitor has no room", shown, "950x450")
    desktop.set_monitors((0, 1000, 700))
    is_right &= has_size("the same once the monitor is larger", shown, "950x650")
    # The root tells its size with that, which isn't about the window.
    rest()
    desktop.set_monitors((0, 1000, 700))
    rest()
    desktop.set_dots(96)
    is_right &= has_size("a small scale again", shown, "760x620")
    desktop.set_dots(120)
    is_right &= has_size("a large one again", shown, "950x650")
    for kind in 17, 18:
        desktop.send(25, 0, struct.pack("<II", other.root, 0x20000) + struct.pack("<BxHII20x", kind, 0, other.root, other.root))
    desktop.tell_root("WM_PROTOCOLS", desktop.atom("WM_DELETE_WINDOW"))
    is_right &= is_awake("the end of another window, and a message for it", other, shown)

    desktop.set_dots(b"\0\0\0\0" + b"\xff" * 64)
    is_right &= has_size("XSETTINGS that make no sense", shown, "760x620")
    # Each time the window has to go on hearing of what happens to it, and of the next program.
    desktop.name_settings(int(shown))
    is_right &= is_awake("XSETTINGS that should be in the window itself", other, shown)
    desktop.name_settings(other.root)
    desktop.tell_dots(120)
    is_right &= has_size("XSETTINGS after they should be in the root", shown, "950x650")
    # Their program ends, which changes nothing, and another one takes its place.
    desktop.link.close()
    time.sleep(0.3)
    is_right &= has_size("XSETTINGS whose program ends", shown, "950x650")
    desktop = Other()
    desktop.tell_dots(96)
    is_right &= has_size("a new program for XSETTINGS", shown, "760x620")
    # What the root has counts more.
    other.change(other.root, other.atom("RESOURCE_MANAGER"), 31, 8, b"Xft.dpi:\t120\n")
    is_right &= has_size("both of them", shown, "950x650")
    other.change(other.root, other.atom("RESOURCE_MANAGER"), 31, 8, b"")
    is_right &= has_size("XSETTINGS alone again", shown, "760x620")
    other.close()
    is_right &= window.wait(5) == 0
    desktop.link.close()
    return is_right


def follows_monitors(other, hyprland, app, window):
    """Whether the window gets the scale of the monitor that it is dragged to, and doesn't stop while Hyprland hangs."""
    time.sleep(0.5)
    hyprland.second, asked = app.pid, hyprland.asked
    for x in range(1, 21):
        run("xdotool", "windowmove", window, str(x), "0")
    is_right = has_size("a move to a monitor with another scale on Hyprland", window, "488x560")
    time.sleep(0.5)
    # Once for the drag and once for the size that came of it, and more if this computer is slow at dragging.
    is_rare = 1 <= hyprland.asked - asked <= 8
    print(f"{'ok     ' if is_rare else 'FAILED '} it is asked once a window rests: {hyprland.asked - asked} times")
    hyprland.manner, asked = "silent", hyprland.asked
    run("xdotool", "windowmove", window, "0", "0")
    end = time.monotonic() + 5
    while hyprland.asked == asked and time.monotonic() < end:
        time.sleep(0.01)
    # From now on, the window manager's messages come here.
    other.send(2, 0, struct.pack("<III", other.root, 0x800, 0x80000))
    began = time.monotonic()
    other.send_message(int(window), "_NET_WM_PING", 7, int(window))
    other.event(33)
    took = time.monotonic() - began
    is_quick = hyprland.asked > asked and took < 0.3
    print(f"{'ok     ' if is_quick else 'FAILED '} a window goes on while Hyprland hangs: it answers after {took:.2f} seconds")
    return is_right and is_rare and is_quick


def keeps_pace(program, env):
    """Whether something that always moves is drawn as often as the screen shows it, which is 60 times a second here."""
    is_right = True

    def check(name, frames, least, most):
        nonlocal is_right
        is_good = least <= frames <= most
        is_right &= is_good
        print(f"{'ok     ' if is_good else 'FAILED '} {name}: {frames:.0f} frames a second, and {least} to {most} are right")

    for has_present in True, False:
        relay = Relay(has_present)
        app = subprocess.Popen([program], env=env | {"DISPLAY": f":{relay.number}"}, stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)

        def say(line):
            app.stdin.write(line + "\n")
            app.stdin.flush()

        def frames():
            say("frames")
            return int(app.stdout.readline())

        def rate(seconds):
            before, began = frames(), time.monotonic()
            time.sleep(seconds)
            return (frames() - before) / (time.monotonic() - began)

        try:
            window = opened("Probe")
            say("move")
            time.sleep(0.3)
            if not has_present:
                check("a display without Present", rate(1), 10, 125)
                continue
            check("in step with the screen", rate(1), 10, 70)
            relay.holds = True
            time.sleep(0.1)
            check("a screen that shows nothing", rate(1.5), 0, 2)
            run("xdotool", "windowfocus", "--sync", window)
            began = time.monotonic()
            run("xdotool", "key", "ctrl+shift+v")
            heard, took = app.stdout.readline().strip(), time.monotonic() - began
            is_heard = heard == "Ctrl+Shift+V" and took < 1
            is_right &= is_heard
            print(f"{'ok     ' if is_heard else 'FAILED '} a key meanwhile: after {took:.2f} seconds")
            relay.holds = False
            time.sleep(2.2)
            check("the same screen once it does again", rate(1), 10, 70)
        finally:
            app.kill()
            app.wait()
    return is_right


def ends_quietly(program, stream, words, status, steps=""):
    """Whether the program ends with this status and without a word if nobody reads its `stdout` or `stderr`."""
    reader, unread = os.pipe()
    os.close(reader)
    streams = {"stdout": subprocess.PIPE, "stderr": subprocess.PIPE} | {stream: unread}
    ran = subprocess.run([program, *words], input=steps, text=True, **streams)
    os.close(unread)
    is_quiet = ran.returncode == status and not ran.stdout and not ran.stderr
    name = " ".join([pathlib.Path(program).name, *words])
    print(f"ok      {name}, and nobody reads {stream}" if is_quiet else
          f"FAILED  {name}, and nobody reads {stream}: status {ran.returncode}, and it says {ran.stdout or ran.stderr!r}")
    return is_quiet


def main():
    program = str(HOME / (sys.argv[1] if len(sys.argv) > 1 else "build/dev/gallery"))
    if not os.path.exists(program):
        sys.exit(f"{program} isn't there. tools/build.sh examples/gallery makes build/dev/gallery")
    folder = pathlib.Path(tempfile.mkdtemp(prefix="brille-window-"))
    server = serve(folder, "1000x700")
    window = None
    try:
        window = subprocess.Popen([program], env=os.environ | {"DISPLAY": DISPLAY, "BRILLE_SCALE": "1"})
        shown = opened("Gallery")
        # With no window manager, keys go to where the pointer is unless a window has the focus.
        run("xdotool", "windowfocus", "--sync", shown)
        script, failed, other = [], False, Other()
        other.app, other.shown = window, folder / "Xvfb_screen0"
        for name, live, headless in STEPS:
            for step in live:
                if callable(step):
                    step(other)
                else:
                    run("xdotool", *[shown if part == "WINDOW" else part for part in step])
                time.sleep(0.03)
            # Out of the window, so that neither the pointer nor what it hovers over is in the picture.
            run("xdotool", "mousemove", "900", "660")
            script += headless + ["move 900 660", "settle"]
            (folder / "steps").write_text("\n".join(script))
            subprocess.run([program, "--script", str(folder / "steps"), "--snap", str(folder / "want.png")], check=True)
            want = picture(folder / "want.png")
            failed |= not same(name, folder, want)
        is_told = other.check_who()
        failed |= not is_told
        print(f"{'ok     ' if is_told else 'FAILED '} whose window it is, and that it answers")
        # What a person did before closing it comes first, and here that waits for a paste.
        other.offer(None)
        run("xdotool", "key", "ctrl+v")
        other.close()
        time.sleep(0.5)
        is_early = window.poll() is not None
        status = window.wait(5)
        failed |= is_early
        print("FAILED  closing: it didn't wait for what came before" if is_early else
              "ok      closing" if status == 0 else f"FAILED  closing: status {status}")

        # A script ends at the tree that nobody reads, or else its last step would fail.
        for unread in (("stdout", ["--help"], 141), ("stdout", ["--scenes"], 141), ("stdout", ["--tree"], 141),
                       ("stdout", ["--bench", "0.05"], 141), ("stdout", ["--script", "-"], 141, "tree\nexpect nothing like this"),
                       ("stdout", ["--tree", "--snap", str(folder / "unread.png")], 141), ("stderr", ["--script", "-"], 1, "expect nothing like this"),
                       ("stderr", ["--unknown"], 2), ("stderr", ["--scene", "unknown"], 2), ("stderr", ["--scene", "unknown", "--tree"], 1)):
            failed |= not ends_quietly(program, *unread)
        with open("/dev/full", "w") as full:
            ran = subprocess.run([program, "--help"], stdout=full, stderr=subprocess.PIPE, text=True)
        is_told = (folder / "unread.png").exists() and ran.returncode == 1 and ran.stderr.startswith("can't print: ")
        failed |= not is_told
        print(f"{'ok     ' if is_told else 'FAILED '} the picture with a tree that nobody reads, and a full disk")

        write_theme(folder)
        extra = {"DISPLAY": DISPLAY, "BRILLE_SCALE": "", "XCURSOR_PATH": str(folder)}
        env = {k: v for k, v in os.environ.items() if not k.startswith("XCURSOR")} | extra
        window = subprocess.Popen([program], env=env)
        shown = opened("Gallery")
        other.enlarge()
        failed |= not has_size("a desktop that resizes windows for its scale", shown, "950x650")
        other.close()
        status |= window.wait(5)

        other.change(other.root, other.atom("RESOURCE_MANAGER"), 31, 8, b"")
        other.shown = folder / "Xvfb_screen0"
        failed |= not follows_xsettings(program, env, other)
        other.divide()
        window = subprocess.Popen([program], env=env)
        shown = opened("Gallery")
        failed |= not has_size("a window on a small monitor", shown, "430x490")
        # At a scale of 1.5 its least size is wider than the monitor's 500 pixels and as high as its 600, so it fills them
        # but for the frame.
        settings = b"Xcursor.size:\t21\nXcursor.theme:\ttest\nXft.dpi:\t144\n"
        other.change(other.root, other.atom("RESOURCE_MANAGER"), 31, 8, settings)
        other.atom("sent")
        subprocess.run([program, "--size", "321.3333x360", "--scale", "1.5", "--snap", str(folder / "want.png")], check=True)
        failed |= not same("another scale", folder, picture(folder / "want.png"))
        run("xdotool", "mousemove", "300", "5")
        time.sleep(0.2)
        is_ours = other.pointer() == ((20, 20, 3, 4), bytes([20, 0, 0, 255]) * 400)
        failed |= not is_ours
        print(f"{'ok     ' if is_ours else 'FAILED '} the desktop's pointer")
        other.change(other.root, other.atom("RESOURCE_MANAGER"), 31, 8, b"")
        failed |= not has_size("the size after another scale", shown, "488x560")
        # Not the way in which a window manager closes one, which asks the app.
        run("xdotool", "windowclose", shown)
        is_gone = window.wait(5) == 1
        failed |= not is_gone
        print(f"{'ok     ' if is_gone else 'FAILED '} a window that another app destroys")

        # Hyprland counts more than this.
        desktop = Other()
        desktop.tell_dots(120)
        other.change(other.root, other.atom("_NET_SUPPORTING_WM_CHECK"), 33, 32, struct.pack("<I", other.window))
        for name, manner, manager, size in (("the scale that Hyprland tells", "quick", b"Hyprland :D", "476x520"),
                                            ("a Hyprland that lets nobody connect", "full", b"Hyprland :D", "430x490"),
                                            ("a Hyprland that never answers", "silent", b"Hyprland :D", "430x490"),
                                            ("a Hyprland that answers byte by byte", "slow", b"Hyprland :D", "430x490"),
                                            ("another display inside of Hyprland", "quick", b"Other", "485x480")):
            other.change(other.window, other.atom("_NET_WM_NAME"), other.atom("UTF8_STRING"), 8, manager)
            other.atom("sent")
            place = folder / name.split()[-1]
            hyprland = Hyprland(place, manner)  # Nobody listens any more once this is gone.
            theirs = {"XDG_RUNTIME_DIR": str(place), "HYPRLAND_INSTANCE_SIGNATURE": "test", "XCURSOR_THEME": "test"}
            window = subprocess.Popen([program], env=env | theirs)
            shown = opened("Gallery")
            failed |= not has_size(name, shown, size)
            if size == "476x520":
                run("xdotool", "mousemove", "301", "6")
                time.sleep(0.2)
                # Hyprland enlarges it by itself.
                is_small = other.pointer()[0] == (20, 20, 3, 4)
                failed |= not is_small
                print(f"{'ok     ' if is_small else 'FAILED '} the pointer there")
                run("xdotool", "mousemove", "300", "5")
                failed |= not follows_monitors(other, hyprland, window, shown)
            other.close()
            status |= window.wait(5)
        desktop.link.close()

        subprocess.run(["tools/build.sh", "tools/probe"], cwd=HOME, check=True, stdout=subprocess.DEVNULL)
        failed |= not keeps_pace(HOME / "build/dev/probe", env)
        window = subprocess.Popen([HOME / "build/dev/probe"], env=env, stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
        run("xdotool", "windowfocus", "--sync", opened("Probe"))
        failed |= not hears_pointer("the pointer and the wheel", window)
        other.offer({"UTF8_STRING": b"text"})
        run("xdotool", "key", "ctrl+shift+v", "ctrl+v")
        got = heard(window, 2)
        is_heard = got == ["Ctrl+Shift+V", "paste text"]
        failed |= not is_heard
        print("ok      an app's own use for Ctrl+Shift+V" if is_heard else f"FAILED  an app's own use for Ctrl+Shift+V: it heard {got}")
        # That is newer than the last key in the window, but the thread's copy is newer still.
        other.offer({"UTF8_STRING": b"someone else's"})
        window.stdin.write("a thread's\n")
        window.stdin.flush()
        other.expect("UTF8_STRING", b"a thread's")
        print("ok      a copy from a thread")
        # While it works, the next line comes, and so does an event, as window managers often send them.
        window.stdin.write("work\n")
        window.stdin.flush()
        time.sleep(0.1)
        other.offer({"UTF8_STRING": b"someone else's"})
        window.stdin.write("a thread's again\n")
        window.stdin.flush()
        other.change(other.root, other.atom("RESOURCE_MANAGER"), 31, 8, b"")
        other.expect("UTF8_STRING", b"a thread's again")
        print("ok      a copy from a thread together with an event")
        other.close("Probe")
        status |= window.wait(5)
        window = subprocess.Popen([HOME / "build/dev/probe"], env=env | {"DISPLAY": without_new_pointer()}, stdout=subprocess.PIPE, text=True)
        opened("Probe")
        failed |= not hears_pointer("the same on a display without XInput 2", window)
        other.close("Probe")
        status |= window.wait(5)
        sys.exit(1 if failed or status else 0)
    finally:
        if window and window.poll() is None:
            window.kill()
        server.terminate()
        server.wait()
        shutil.rmtree(folder)


if __name__ == "__main__":
    main()
