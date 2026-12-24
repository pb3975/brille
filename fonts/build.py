# /// script
# requires-python = ">=3.10"
# dependencies = ["fonttools>=4.50"]
# ///
"""Builds the fonts that the library or an app embeds, as byte strings in Rattle source.

    uv run fonts/build.py [--wide] OUTPUT.rt LICENSE.txt[,LICENSE.txt..] NAME=FONT.ttf..

This made the library's own, and `--wide` is for an app that shows what others write:

    uv run fonts/build.py crates/paint/src/faces.rt fonts/OFL-Inter.txt,fonts/OFL-JetBrainsMono.txt \\
        INTER_REGULAR=Inter-Regular.ttf INTER_MEDIUM=Inter-Medium.ttf INTER_SEMIBOLD=Inter-SemiBold.ttf \\
        JETBRAINS_MONO=JetBrainsMono-Regular.ttf

Each font is cut to the characters below, loses its hinting and its OpenType layout tables, and gets
back its pair kerning as a plain `kern` table, which is all that the text code reads.

A cut font is a changed one, so its license must allow that under its own name. The SIL Open Font
License does if it names no Reserved Font Name.
"""
import io
import sys
from pathlib import Path

from fontTools import subset
from fontTools.ttLib import TTFont, newTable
from fontTools.ttLib.tables._k_e_r_n import KernTable_format_0

CHARACTERS = (
    [*range(0x20, 0x7F), *range(0xA0, 0x180)]
    + [0x2013, 0x2014, 0x2018, 0x2019, 0x201C, 0x201D, 0x2022, 0x2026, 0x20AC, 0x2122]
    + [0x2190, 0x2191, 0x2192, 0x2193, 0x2318, 0x21E7, 0x2212, 0x00D7, 0x2264, 0x2265, 0x2260, 0x2713, 0xFFFD]
    # Romanian, Greek and Cyrillic, the quotes that open below the line, and the sign for a number.
    + [*range(0x218, 0x21C), *range(0x384, 0x3CF), *range(0x400, 0x460), 0x490, 0x491, 0x201A, 0x201E, 0x2116]
    # What goes into a formula.
    + [0x2070, *range(0x2074, 0x208A)]
    + [0x2032, 0x2033, 0x2202, 0x2206, 0x220F, 0x2211, 0x221A, 0x221E, 0x222B, 0x2248, 0x232B, 0x21B5]
    + [0x02E3, 0x02B8, 0x207F]
    # Small signs that labels use: arrows, stars, dots and triangles.
    + [0x2039, 0x203A, 0x21A9, 0x238B, 0x2605, 0x25B2, 0x25B6, 0x25BC, 0x25C0, 0x25C6, 0x25C7, 0x25CB, 0x25CF]
)
# What `--wide` adds: more of the punctuation and signs that are in documents.
MORE_CHARACTERS = (
    [*range(0x2010, 0x2016), 0x2020, 0x2021, 0x2030, 0x2032, 0x2033, 0x2039, 0x203A, 0x2044]
    + [0x2070, *range(0x2074, 0x207A), *range(0x2080, 0x208A), 0x20A4, 0x20BD, 0x20B9, 0x2126, 0x212E]
    + [0x2194, 0x2195, 0x2202, 0x2206, 0x220F, 0x2211, 0x221A, 0x221E, 0x222B, 0x2248]
    + [0x25A0, 0x25A1, 0x25AA, 0x25AB, 0x25B2, 0x25B6, 0x25BA, 0x25BC, 0x25C6, 0x25CA, 0x25CB, 0x25CF, 0x25E6]
    + [0x2605, 0x2606, 0x2610, 0x2611, 0x2717, 0xFB01, 0xFB02]
)
QUOTES = [0xAB, 0xBB, 0x2013, 0x2014, 0x2018, 0x2019, 0x201A, 0x201C, 0x201D, 0x201E, 0x2026]
SMALLEST_KERN = 1 / 200  # of an em


def pairs(font, names):
    """The horizontal advance adjustment of each pair of glyphs, from the font's `kern` feature."""
    gpos = font["GPOS"].table
    wanted = {i for f in gpos.FeatureList.FeatureRecord if f.FeatureTag == "kern" for i in f.Feature.LookupListIndex}
    found = {}
    for index in sorted(wanted):
        for table in gpos.LookupList.Lookup[index].SubTable:
            table = table.ExtSubTable if table.LookupType == 9 else table
            if table.LookupType != 2:
                continue
            covered = [g for g in table.Coverage.glyphs if g in names]
            for left in covered:
                if table.Format == 1:
                    records = table.PairSet[table.Coverage.glyphs.index(left)].PairValueRecord
                    for r in records:
                        if r.SecondGlyph in names and r.Value1:
                            found.setdefault((left, r.SecondGlyph), getattr(r.Value1, "XAdvance", 0))
                else:
                    row = table.Class1Record[table.ClassDef1.classDefs.get(left, 0)].Class2Record
                    for right in names:
                        value = row[table.ClassDef2.classDefs.get(right, 0)].Value1
                        amount = getattr(value, "XAdvance", 0) if value else 0
                        if amount:
                            found.setdefault((left, right), amount)
    return found


def build(path, is_wide):
    # The same input gives the same output, so the time of the build is left out.
    font = TTFont(path, recalcTimestamp=False)
    cmap = font.getBestCmap()
    wanted = CHARACTERS + MORE_CHARACTERS if is_wide else CHARACTERS
    characters = [c for c in wanted if c in cmap]
    # Kerning is kept only where both sides are ASCII letters, digits or punctuation: that is most of the text. A
    # wide font has the curly quotes and the dashes too.
    names = {cmap[c] for c in characters if c < 0x7F or (is_wide and c in QUOTES)}
    is_fixed = font["post"].isFixedPitch or font["hmtx"][cmap[ord("i")]][0] == font["hmtx"][cmap[ord("m")]][0]
    kerning = {} if is_fixed else pairs(font, names)

    options = subset.Options()
    options.hinting = False
    options.layout_features = []
    options.notdef_outline = True
    options.name_IDs = [0, 1, 2, 13, 14]
    options.drop_tables += ["GSUB", "GPOS", "GDEF", "STAT", "MVAR", "DSIG", "meta", "gasp"]
    cut = subset.Subsetter(options)
    cut.populate(unicodes=characters)
    cut.subset(font)

    least = font["head"].unitsPerEm * SMALLEST_KERN
    kerning = {k: v for k, v in kerning.items() if abs(v) >= least}
    if kerning:
        table = KernTable_format_0()
        table.version, table.coverage, table.format, table.tupleIndex = 0, 1, 0, None
        table.apple = False
        table.kernTable = kerning
        font["kern"] = newTable("kern")
        font["kern"].version, font["kern"].kernTables = 0, [table]

    out = io.BytesIO()
    font.save(out)
    data = out.getvalue()
    print(f"{Path(path).name}: {len(characters)} characters, {len(kerning)} pairs, {len(data)} bytes", file=sys.stderr)
    return data


def quote(data):
    lines = []
    for start in range(0, len(data), 48):
        lines.append("".join(f"\\x{b:02x}" for b in data[start : start + 48]))
    return "b\"" + "\\\n".join(lines) + "\""


def main():
    arguments = sys.argv[1:]
    is_wide = "--wide" in arguments
    output, licenses, *faces = [a for a in arguments if a != "--wide"]
    text = ["//! Fonts for this crate to embed. Brille's `fonts/build.py` writes this file.", "//!"]
    for path in licenses.split(","):
        # The first line of a license says whose the font is.
        owner = Path(path).read_text().splitlines()[0].split(" (http")[0].strip()
        text.append(f"//! {owner}: under the SIL Open Font License 1.1, see `{path}`.")
    text.append("")
    for face in faces:
        name, path = face.split("=", 1)
        text.append(f"pub static {name}: &'static [u8] = {quote(build(path, is_wide))};\n")
    Path(output).write_text("\n".join(text))


main()
