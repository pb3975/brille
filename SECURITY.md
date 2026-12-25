# Security

Please don't open a public issue for a hole. Use "Report a vulnerability" under the Security tab of this repository. Only the newest release gets repairs.

These come from outside, and can be made to do harm:

- **The library** reads what the X server sends, the clipboard of other apps, the desktop's settings and its cursor theme.
- **The apps** read documents, sheets, pictures and molecules: `.docx`, `.xlsx`, `.csv`, `.png`, `.pdb` and others.

A way for one of these to run code, to read or change a file that nobody chose, or to get an app's data out is what matters most. A file or a paste that makes an app panic, hang or take all memory is a bug too. Open a normal issue for that.

Rattle's prover checks all code here for memory safety, and [What is proved](README.md#what-is-proved) says what that covers. If you find a hole in it all the same, something that we take on trust is wrong, most likely in Rattle. Then please tell [its makers](https://github.com/anthropics/rattle) as well. Programs from `tools/build.sh` aren't checked, so try it with one that Bazel made.

X11 lets each program on a display read the keys and the windows of all others. That is how X11 works, and Brille can't change it.
