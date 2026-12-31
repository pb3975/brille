# How fast Brille is

Brille draws on the CPU, on one core. That makes small changes quick, but a library that draws on the graphics card is faster when much of a large window changes in each frame.

All of this was measured on December 27, 2026, on one core of a Ryzen 9 9955HX, which has 16 of them and 32 threads. It is a fast processor, so expect more time on an older one. The programs are optimized, as `tools/build.sh --o3` makes them, unless it says otherwise. The download of v0.1.0 is older than this and slower.

## One frame

[The board](board/src/main.rt) is a window of 3200x2000 pixels with 40 rows of text, bars and numbers, in 321 elements. Before each frame, its state changes, and the whole view runs again:

| | View and layout | In all | Pixels drawn |
|---|---|---|---|
| A clock and a bar change in every row | 0.10 ms | 0.25 ms | 307,965 |
| Only those of one row change | 0.09 ms | 0.10 ms | 29,678 |

A display with 120 frames a second leaves 8.3 ms for each. With 1,000 rows instead of 40, the view and the layout take about 3 ms.

With 10,000 rows that can be scrolled, of which about 44 show and all change in each frame:

| | View and layout | In all |
|---|---|---|
| All rows have elements | 102 ms | 103 ms |
| A `long_list`, which has elements for about 90 of them | 0.30 ms | 0.54 ms |

These two are from December 31, 2026, and [the lowest of 7 runs](samples/long.txt), since other programs were running too. On a quiet computer they take less: the first row of the table above took 0.14 and 0.35 ms at that time.

These are [the gallery](../examples/gallery/src/main.rt) in a window of that size too, and [the monitor](../examples/monitor/src/main.rt) in one of 860x640:

| | Optimized | Dev build |
|---|---|---|
| Drawing all 6,400,000 pixels, by page of the gallery | 1.6 to 2.6 ms | 3.0 to 4.2 ms |
| The same with a dialog over the dimmed page | 3.9 ms | 12.5 ms |
| The monitor, live, where rows glide to new places each second | 4% of a core | 7% of a core |
| The same at 2x | 6% of a core | 10% of a core |

The two rows of the monitor are from December 31, 2026, with [a sample of their own](samples/monitor.txt). It took 6 to 14% before frames followed the display, since Xvfb shows 60 a second and Brille drew up to 120. On a screen with more of them it takes more.

On Xvfb, the gallery shows its first frame 4 ms after it starts, and takes 6 MB of memory. In a window of 2560x2600 pixels it takes 53 MB. An app where nothing moves waits for events, and uses no CPU.

<img src="../docs/images/monitor.png" width="700" alt="A system monitor made with Brille">

This is the monitor. The numbers in the picture are made up, and those above it are measured.

## What the times leave out

The times for a frame end when its pixels are in Brille's memory. **Sending them to the X server comes on top,** over a socket and without shared memory so far. On Xvfb, that took 0.3 ms for the board when every row changes, and 4.5 to 4.7 ms for a whole window of the gallery, which is longer than drawing it. A real display then shows the frame at its next refresh, and nobody has measured the time from a key to the light on the screen.

Usually far less than a window is redrawn, since only what changed is. But for any change, however small, the whole view runs and all of it is laid out again.

## The samples

[window.txt](samples/window.txt) has the numbers of the tables, each with its command, and [sending.txt](samples/sending.txt) those for sending, with the patch that makes an app print them. For the first, get the compiler with `tools/get-rattle.sh`, as in [Setting up](../README.md#setting-up), and Xvfb. This takes about two minutes, in which the computer should be quiet:

```sh
tools/build.sh examples/gallery examples/monitor
tools/build.sh --o3 examples/gallery examples/monitor bench/board
bench/window.py
```

Each number is the median of 21 runs, but the memory and the monitor's share of a core are from one. A run of the board is 300 frames, or 12 with 10,000 rows that all have elements, and gives their mean.

For an app of your own, `build/o3/NAME --bench 5` prints how long its frames take.
