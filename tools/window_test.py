#!/usr/bin/env python3
"""Drives the gallery in a real X11 window, and checks that it looks just as it does with no window.

It starts a private Xvfb, uses xdotool for the pointer and the keyboard, and compares each pixel of the window with a
headless run of the same steps. Both programs come from the PATH, or from .toolchain/x11/root.
"""

import os
import pathlib
import shutil
import socket
import struct
import subprocess
import sys
import tempfile
import time
import zlib

HOME = pathlib.Path(__file__).resolve().parent.parent
LOCAL = HOME / ".toolchain/x11/root/usr"
DISPLAY = None  # Set by `serve`.
WIDTH, HEIGHT = 760, 620

# Each step does the same to the window and to the headless run.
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


def screen(path):
    """The window's pixels, as rows of RGB bytes, from Xvfb's framebuffer."""
    data = path.read_bytes()
    head = struct.unpack(">25I", data[:100])
    start, stride = head[0] + head[19] * 12, head[12]
    rows = []
    for y in range(HEIGHT):
        row = data[start + y * stride:start + y * stride + WIDTH * 4]
        rgb = bytearray(WIDTH * 3)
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
    head = struct.pack(">IIBBBBB", WIDTH, HEIGHT, 8, 2, 0, 0, 0)
    body = zlib.compress(b"".join(b"\0" + row for row in rows))
    path.write_bytes(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", head) + chunk(b"IDAT", body) + chunk(b"IEND", b""))


def close(title="Gallery"):
    """Asks every window with a title to close, as a window manager would."""
    link = socket.socket(socket.AF_UNIX)
    link.connect(f"/tmp/.X11-unix/X{DISPLAY[1:]}")

    def read(size):
        data = b""
        while len(data) < size:
            data += link.recv(size - len(data))
        return data

    def atom(name):
        padding = -len(name) % 4
        link.sendall(struct.pack("<BBHHxx", 16, 0, 2 + (len(name) + padding) // 4, len(name)) + name + bytes(padding))
        return struct.unpack("<8xI", read(32)[:12])[0]

    link.sendall(struct.pack("<BxHHHHxx", 0x6C, 11, 0, 0, 0))
    read(struct.unpack("<6xH", read(8))[0] * 4)
    protocols, delete = atom(b"WM_PROTOCOLS"), atom(b"WM_DELETE_WINDOW")
    for window in run("xdotool", "search", "--name", title).split():
        event = struct.pack("<BBHII5I", 33, 32, 0, int(window), protocols, delete, 0, 0, 0, 0)
        link.sendall(struct.pack("<BBHII", 25, 0, 11, int(window), 0) + event)
    # An answer to a last question shows that the server has read all of it.
    atom(b"WM_PROTOCOLS")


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


def main():
    program = str(HOME / (sys.argv[1] if len(sys.argv) > 1 else "build/dev/gallery"))
    if not os.path.exists(program):
        sys.exit(f"{program} isn't there. tools/build.sh examples/gallery makes build/dev/gallery")
    folder = pathlib.Path(tempfile.mkdtemp(prefix="brille-window-"))
    server = serve(folder, "1000x700")
    window = None
    try:
        window = subprocess.Popen([program], env=os.environ | {"DISPLAY": DISPLAY, "BRILLE_SCALE": "1"})
        shown = run("xdotool", "search", "--sync", "--onlyvisible", "--name", "Gallery").split()[0]
        # With no window manager, keys go to where the pointer is unless a window has the focus.
        run("xdotool", "windowfocus", "--sync", shown)
        script, failed = [], False
        for name, live, headless in STEPS:
            for step in live:
                run("xdotool", *[shown if part == "WINDOW" else part for part in step])
                time.sleep(0.03)
            # Out of the window, so that neither the pointer nor what it hovers over is in the picture.
            run("xdotool", "mousemove", "900", "660")
            script += headless + ["move 900 660", "settle"]
            (folder / "steps").write_text("\n".join(script))
            subprocess.run([program, "--script", str(folder / "steps"), "--snap", str(folder / "want.png")], check=True)
            want = picture(folder / "want.png")
            for _ in range(60):
                got = screen(folder / "Xvfb_screen0")
                if got == want:
                    break
                time.sleep(0.05)
            wrong = [y for y in range(HEIGHT) if got[y] != want[y]]
            if wrong:
                failed = True
                out = HOME / "build/window-test"
                out.mkdir(parents=True, exist_ok=True)
                save(out / f"{name}, window.png", got)
                save(out / f"{name}, headless.png", want)
            print(f"{'ok     ' if not wrong else 'FAILED '} {name}" + (f": rows {wrong[0]} to {wrong[-1]} differ" if wrong else ""))
        close()
        status = window.wait(5)
        print("ok      closing" if status == 0 else f"FAILED  closing: status {status}")
        sys.exit(1 if failed or status else 0)
    finally:
        if window and window.poll() is None:
            window.kill()
        server.terminate()
        server.wait()
        shutil.rmtree(folder)


if __name__ == "__main__":
    main()
