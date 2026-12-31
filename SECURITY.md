# Security

Please don't open a public issue for a hole. Use "Report a vulnerability" under the Security tab of this repository. Only the newest release gets repairs.

These come from outside, and can be made to do harm:

- **The library** reads what the X server sends, the clipboard of other apps, the desktop's settings and its cursor theme, what Hyprland says about its monitors and windows, and the PNG files and fonts that an app gives it.
- **The six apps** read documents, sheets, pictures and molecules. They are in [their own repository](https://github.com/pb3975/brille-apps), so please report a hole in one of them there. If you can't tell which it is, either place is fine.

A way for one of these to run code, to read or change a file that nobody chose, or to get an app's data out is what matters most. A picture or a paste that makes an app panic, hang or take all memory is a bug too. Open a normal issue for that.

Rattle's prover checks the library and its examples for memory safety, and [What is proved](docs/proofs.md) says what that covers. Rattle itself is a research preview that isn't security audited, and has known holes. If you find a hole in it all the same, something that we take on trust is wrong, most likely in Rattle. Then please tell [its makers](https://github.com/anthropics/rattle) as well. Programs from `tools/build.sh` aren't checked, so try it with one that Bazel made.

X11 lets each program on a display read the keys and the windows of all others. That is how X11 works, and Brille can't change it.
