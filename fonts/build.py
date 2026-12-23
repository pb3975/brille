# /// script
# requires-python = ">=3.10"
# dependencies = ["fonttools>=4.50"]
# ///
"""Builds the fonts that the library embeds, as byte strings in Rattle source.

    uv run fonts/build.py INTER_DIR JETBRAINS_MONO_DIR OUTPUT.rt

Each font is cut to the characters below, loses its hinting and its OpenType layout tables, and gets
back its pair kerning as a plain `kern` table, which is all that the text code reads.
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
    # Greek, and what goes into a formula.
    + [*range(0x391, 0x3AA), *range(0x3B1, 0x3CA), 0x2070, *range(0x2074, 0x208A)]
    + [0x2032, 0x2033, 0x2202, 0x2206, 0x220F, 0x2211, 0x221A, 0x221E, 0x222B, 0x2248, 0x232B, 0x21B5]
    + [0x02E3, 0x02B8, 0x207F]
    # Small signs that labels use: arrows, stars, dots and triangles.
    + [0x2039, 0x203A, 0x21A9, 0x238B, 0x2605, 0x25B2, 0x25B6, 0x25BC, 0x25C0, 0x25C6, 0x25C7, 0x25CB, 0x25CF]
)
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


def build(path, kerned):
    font = TTFont(path)
    cmap = font.getBestCmap()
    characters = [c for c in CHARACTERS if c in cmap]
    # Kerning is kept only where both sides are ASCII letters, digits or punctuation: that is most of the text.
    names = {cmap[c] for c in characters if c < 0x7F}
    kerning = pairs(font, names) if kerned else {}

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
    inter, mono, output = map(Path, sys.argv[1:])
    faces = [
        ("INTER_REGULAR", inter / "Inter-Regular.ttf", True),
        ("INTER_MEDIUM", inter / "Inter-Medium.ttf", True),
        ("INTER_SEMIBOLD", inter / "Inter-SemiBold.ttf", True),
        ("JETBRAINS_MONO", mono / "JetBrainsMono-Regular.ttf", False),
    ]
    text = [
        "//! The fonts that every app has. `fonts/build.py` writes this file.",
        "//!",
        "//! Inter is (c) The Inter Project Authors, and JetBrains Mono is (c) The JetBrains Mono Project Authors.",
        "//! Both are under the SIL Open Font License 1.1: see `fonts/OFL-Inter.txt` and `fonts/OFL-JetBrainsMono.txt`.",
        "",
    ]
    for name, path, kerned in faces:
        text.append(f"pub static {name}: &'static [u8] = {quote(build(path, kerned))};\n")
    output.write_text("\n".join(text))


main()
