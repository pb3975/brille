# Limits

What Brille can't do yet, or does differently from what you may expect. It runs only on x86-64 Linux, with a processor that has AVX2, and draws only on the CPU.

## Accessibility

Screen readers get nothing. Elements have roles and labels, but only `--tree` shows them. The components work from the keyboard alone.

## The desktop

- On Wayland it needs XWayland. So far it has only been tested without a screen: on Xvfb, a virtual display, and in scripted sessions of GNOME, KDE, COSMIC, Hyprland, Sway, i3, Openbox and the window managers of Xfce and MATE.
- An app has one window. Its icon is the first letter of its name, or what `App::icon` draws. GNOME shows neither, since it takes icons from installed apps only.
- What two fingers scroll on a touchpad stops when they do, and doesn't glide on. Pinches do nothing. On a display without XInput 2.1, a touchpad scrolls in the steps of a wheel. So far only a virtual touchpad has been tried, in Sway.
- Files can't be dropped on a window, the middle button doesn't paste what is selected, and dark or light is the app's choice and not the desktop's.
- The clipboard takes text only. A paste is cut after 64 MB, and in a field after 64 KB. A notice then says that the rest was left out, but only until the next key or click, so who types on at once can miss it. What an app copied is gone when it closes, unless the desktop keeps it.
- On Hyprland a window follows another scale only after it has moved or got another size, a quarter of a second later. That was tested with a stand-in for Hyprland, and not yet with two monitors.
- Frames are in step with the screen if the display has the Present extension, as Xorg and XWayland do. On one without it, a clock limits them to 120 a second, and a frame can show in two parts. So can the first one after a pause, on Xorg without a compositor, since it doesn't wait for the screen.
- If something moves by less than a pixel for each frame of a screen with more than 120 a second, it can come a frame late.
- A window that is minimized draws nothing. If the desktop doesn't say that one can't be seen, but asks for no frames of it either, XWayland makes it draw once a second. Sway does so for another workspace and for a window that is fully covered: there it was measured, with XWayland 26.1. KDE, COSMIC and Hyprland don't say so for another workspace either, and nobody has measured yet how often a window draws there. On Xorg, a covered window goes on drawing under a compositor.
- There is no sound.

## Text and typing

- Each character is one glyph, with kerning. There are no ligatures, and no scripts that need shaping or run from right to left, such as Arabic. An accent that is a character of its own doesn't get onto its letter.
- The fonts, Inter and JetBrains Mono, cover most languages of Europe: Latin letters, modern Greek, and the Cyrillic of Russian, Ukrainian and their neighbors. Vietnamese and Kazakh, for example, show boxes, and so do emoji. There is no italic. An app can bring fonts of its own, but a letter that one of them lacks isn't looked for in another.
- Accents can be typed with dead keys. There is no input method and no Compose key, so Chinese, Japanese and Korean can't be typed.
- On a display without the extension XKEYBOARD, only the first two keyboard layouts that are set up work, and AltGr with the second one can give the first one's signs. The displays of today all have it.
- A `text` has one font and one color, so a sentence can't have a bold word in it. Outside of fields, text can't be selected. A field has a single line.

## Layout and drawing

- A row or a column ends after about 8.4 million points, and nothing in it is longer. What would come after that is all in one place, at the end.
- Rows don't wrap onto a next line, and menus have no menus in them. The bar of what scrolls only shows where it is, and can't be dragged.
- The whole view is built and laid out for each change, so a list of thousands of rows should only have elements for those that show. The kit's `long_list` does that, if all rows have one height. No element can ask for more than 1,000,000 points, so it leaves out the rows after the first 33,333 if they have 30 points each. Tab and the focus don't get to rows that are far from those that show, unless the app says which one is chosen.
- Elements can't animate out, only in. If rounded clips are inside of each other, only the innermost one rounds its corners.
- Pictures are PNG only, with 8 bits for each color, and are written without transparency. On a canvas, text can't be turned.
