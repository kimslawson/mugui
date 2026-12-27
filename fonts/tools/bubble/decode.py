#!/usr/bin/env python3
"""Decode the Bubble Bot text fonts (fetched by fetch.mjs) into fonts you can use.

    python3 decode.py            ../../bubble/cache/*.bin -> ../../bubble/bot-{small,medium,large}.bdf
    python3 decode.py --source   also ../../src/bot-*.json, so tools/mugfont.py builds them
                                 for mugtext and adds them to the designer and catalogue
    python3 decode.py SIZE FILE.bin OUT.bdf     one file

The Bot's talPrintText sends a text and a size to Bubble's text service, which
returns a small font file holding just those characters. Its format (all of it
accounted for on 94-character files):

  u8 glyph count, u8 0x10 (the screen height), then per glyph:
  u32 BE code point, u8 advance, u8 0, i8 top (pixels relative to the line's
  base, negative = up), u8 width, u8 height, ff ff, u8 bitmap bytes (= height),
  bitmap: width x height bits packed row after row, MSB first, zero padded.

The space comes back with no pixels. MicroPyxel gives such glyphs zero width,
so the BDF gives it a blank 1 x 1 bitmap to keep its advance.

The fonts belong to Bubble (Jeejio): use them in your own apps on the mug, and
keep the files out of public repositories (bubble/ and src/bot-* are ignored
by git in this folder).
"""

import json
import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
FONTS = os.path.dirname(os.path.dirname(HERE))
CACHE = os.path.join(FONTS, "bubble", "cache")
OUT = os.path.join(FONTS, "bubble")
SIZES = ("small", "medium", "large")


def decode(path):
    b = open(path, "rb").read()
    n, i, glyphs = b[0], 2, []
    for _ in range(n):
        cp, = struct.unpack(">I", b[i:i + 4])
        adv, yoff, w, h, nb = b[i + 4], struct.unpack("b", b[i + 6:i + 7])[0], b[i + 7], b[i + 8], b[i + 11]
        i += 12
        bits = "".join(format(x, "08b") for x in b[i:i + nb])
        i += nb
        glyphs.append({"cp": cp, "adv": adv, "top": yoff, "w": w, "h": h,
                       "rows": [bits[r * w:(r + 1) * w] for r in range(h)]})
    if i != len(b):
        raise ValueError("%s: parsed %d of %d bytes" % (path, i, len(b)))
    return glyphs


def baseline(glyphs):
    """Where most capitals end (Q and J may dip below it)."""
    bottoms = [g["top"] + g["h"] for g in glyphs if chr(g["cp"]).isupper()]
    return max(set(bottoms), key=bottoms.count)


def bdf(size, glyphs, out):
    base = baseline(glyphs)
    inked = [g for g in glyphs if g["w"]]
    asc = base - min(g["top"] for g in inked)
    desc = max(g["top"] + g["h"] for g in inked) - base
    if not any(g["cp"] == 32 for g in glyphs):
        glyphs = [{"cp": 32, "adv": glyphs[0]["adv"], "top": base - 1, "w": 0, "h": 0, "rows": []}] + glyphs
    maxw = max(g["w"] for g in inked)
    lines = ["STARTFONT 2.1",
             "FONT -Bubble-Bot text %s-Medium-R-Normal--%d-%d0-75-75-C-%d0-ISO10646-1"
             % (size.title(), asc + desc, asc + desc, glyphs[0]["adv"]),
             "SIZE %d 75 75" % (asc + desc),
             "FONTBOUNDINGBOX %d %d 0 %d" % (maxw, asc + desc, -desc),
             "COMMENT Decoded from Bubble's text service (talPrintText %s); the font is Bubble's" % size,
             "STARTPROPERTIES 3",
             'FAMILY_NAME "Bubble Bot text %s"' % size.title(),
             "FONT_ASCENT %d" % asc, "FONT_DESCENT %d" % desc,
             "ENDPROPERTIES", "CHARS %d" % len(glyphs)]
    for g in sorted(glyphs, key=lambda g: g["cp"]):
        w, h, rows = g["w"], g["h"], g["rows"]
        if w == 0:                       # blank: 1 x 1 so MicroPyxel keeps the advance
            w, h, rows = 1, 1, ["0"]
            yoff = 0
        else:
            yoff = base - (g["top"] + g["h"])
        lines += ["STARTCHAR U+%04X" % g["cp"], "ENCODING %d" % g["cp"],
                  "SWIDTH %d 0" % (g["adv"] * 1000 // (asc + desc)), "DWIDTH %d 0" % g["adv"],
                  "BBX %d %d 0 %d" % (w, h, yoff), "BITMAP"]
        nbytes = (w + 7) // 8
        for r in rows:
            lines.append("%0*X" % (nbytes * 2, int(r.ljust(nbytes * 8, "0"), 2)))
        lines.append("ENDCHAR")
    lines.append("ENDFONT")
    with open(out, "w") as fh:
        fh.write("\n".join(lines) + "\n")
    print("%s: %d glyphs, ascent %d, descent %d, advance %s -> %s"
          % (size, len(glyphs), asc, desc, sorted({g["adv"] for g in glyphs}), out))


def source(size, glyphs):
    """The font as a mug font source (src/<id>.json, as tools/mugfont.py reads it):
    y = 0 is the top of the capitals, advances as the service gives them."""
    base = baseline(glyphs)
    caps = [base - g["top"] for g in glyphs if chr(g["cp"]).isupper() and g["w"]]
    cap = max(set(caps), key=caps.count)
    xs = [base - g["top"] for g in glyphs if chr(g["cp"]) in "acemnorsuvwxz" and g["w"]]
    inked = [g for g in glyphs if g["w"]]
    desc = max(g["top"] + g["h"] for g in inked) - base
    adv = max(set(g["adv"] for g in glyphs), key=[g["adv"] for g in glyphs].count)
    out = {"id": "bot-" + size.lower(), "name": "Bubble Bot text " + size.title(), "version": 1,
           "description": "Bubble's talPrintText %s font, decoded from its text service by "
                          "tools/bubble/decode.py. The font is Bubble's: keep it out of public "
                          "repositories." % size,
           "metrics": {"cap": cap, "x_height": max(set(xs), key=xs.count) if xs else cap,
                       "descent": desc, "line_height": cap + desc + 1, "tracking": 1, "space": adv},
           "kerning": {}, "glyphs": {}}
    for g in sorted(glyphs, key=lambda g: g["cp"]):
        rows = [r.replace("1", "#").replace("0", ".") for r in g["rows"]]
        gl = {"rows": rows, "y": g["top"] - (base - cap) if g["w"] else 0, "advance": g["adv"]}
        out["glyphs"][chr(g["cp"])] = gl
    out["glyphs"].setdefault(" ", {"rows": [], "y": 0, "advance": adv})
    return out


def main():
    args = sys.argv[1:]
    if len(args) == 3:
        size, src, out = args
        bdf(size.upper(), decode(src), out)
        return
    want_source = "--source" in args
    os.makedirs(OUT, exist_ok=True)
    for size in SIZES:
        path = os.path.join(CACHE, size + ".bin")
        if not os.path.exists(path):
            sys.exit("%s is missing: run `node fetch.mjs` first" % path)
        glyphs = decode(path)
        bdf(size.upper(), glyphs, os.path.join(OUT, "bot-%s.bdf" % size))
        if want_source:
            sys.path.insert(0, os.path.dirname(HERE))
            import mugfont
            dest = mugfont.save(source(size, glyphs))
            print("  source ->", dest)
    if want_source:
        print("Now build them: python3 %s" % os.path.join("tools", "mugfont.py"))


if __name__ == "__main__":
    main()
