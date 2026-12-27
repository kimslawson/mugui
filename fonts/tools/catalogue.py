#!/usr/bin/env python3
"""Font catalogue pieces: metrics, specimen sheets, fonts.md and designer.html.

Used by tools/mugfont.py (fonts built from src/), editor/server.py, and the
working repo's fontprobe (fonts measured on the mug). A catalogue entry is
<id>.json beside this folder: every glyph's bitmap and metrics, as drawn.
"""

import json
import os
import re
import struct
import zlib

HERE = os.path.dirname(os.path.abspath(__file__))
SCREEN_W, SCREEN_H = 32, 16
PROBE_Y = 3          # fontprobe draws its test text at y = 3


def metrics(font):
    g = [v for v in font["glyphs"].values() if v["w"]]
    if not g:
        return None
    top = min(v["y0"] for v in g)
    bottom = max(v["y0"] + v["h"] for v in g)
    advs = sorted({v["advance"] for v in font["glyphs"].values() if v["w"] or v["char"] == " "})
    return {
        "top": top, "bottom": bottom, "line_height": bottom - top + 1,
        "advances": advs, "max_w": max(v["w"] for v in g), "max_h": max(v["h"] for v in g),
        "drawn": len(g), "blank": len(font["glyphs"]) - len(g),
    }


def write_png(path, pixels, w, h):
    raw = b"".join(b"\x00" + b"".join(struct.pack(">I", c)[1:] for c in row) for row in pixels)

    def chunk(t, d):
        return struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d) & 0xFFFFFFFF)
    with open(path, "wb") as fh:
        fh.write(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
                 + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b""))


def sheet(font, label_font, path, scale=8, per_row=16):
    m = metrics(font)
    glyphs = [(c, v) for c, v in sorted(font["glyphs"].items()) if v["w"] or c == 32]
    left = min(0, min(v["x0"] for _, v in glyphs))
    right = max(max(v["advance"] for _, v in glyphs), max(v["x0"] + v["w"] for _, v in glyphs))
    top, bottom = min(0, m["top"]), max(m["bottom"], 0)
    gw, gh = right - left, bottom - top
    label_h = 7 * 2 + 4
    cell_w, cell_h = gw * scale + 6, gh * scale + label_h + 6
    rows = (len(glyphs) + per_row - 1) // per_row
    W, H = per_row * cell_w + 8, rows * cell_h + 8
    BG, GRID, BOX, BASE, INK, LABEL = 0x14161A, 0x22252B, 0x2E3440, 0x4A3030, 0xF2F2F2, 0x8A93A6
    img = [[BG] * W for _ in range(H)]

    def rect(x, y, w, h, c):
        for yy in range(max(0, y), min(H, y + h)):
            row = img[yy]
            for xx in range(max(0, x), min(W, x + w)):
                row[xx] = c

    def text(x, y, s, c, sc):
        lg = label_font["glyphs"] if label_font else {}
        for ch in s:
            g = lg.get(ord(ch))
            if g and g["w"]:
                for ry, r in enumerate(g["rows"]):
                    for rx, bit in enumerate(r):
                        if bit == "1":
                            rect(x + (g["x0"] + rx) * sc, y + (g["y0"] + ry) * sc, sc, sc, c)
            x += (g["advance"] if g else 4) * sc

    for n, (code, g) in enumerate(glyphs):
        cx = 4 + (n % per_row) * cell_w + 3
        cy = 4 + (n // per_row) * cell_h + 3
        ox, oy = cx - left * scale, cy - top * scale     # text() origin
        for yy in range(gh):                              # pixel grid
            for xx in range(gw):
                rect(cx + xx * scale, cy + yy * scale, scale - 1, scale - 1, GRID)
        rect(ox, oy, g["advance"] * scale - 1, scale - 1, BASE)   # origin row, advance wide
        for yy in range(gh):                                      # advance box edge
            rect(ox + g["advance"] * scale - 1, cy + yy * scale, 1, scale - 1, BOX)
        for ry, r in enumerate(g["rows"]):
            for rx, bit in enumerate(r):
                if bit == "1":
                    rect(ox + (g["x0"] + rx) * scale, oy + (g["y0"] + ry) * scale, scale - 1, scale - 1, INK)
        text(cx, cy + gh * scale + 4, "%X" % code if code > 255 else "%d" % code, LABEL, 2)
    write_png(path, img, W, H)


def fit_table(font):
    """How much fits on the screen, for Latin (codes < 256) and wide characters."""
    m = metrics(font)
    out = {}
    for label, pick in (("latin", lambda c: c < 256), ("wide", lambda c: c >= 256)):
        g = [v for c, v in font["glyphs"].items() if v["w"] and pick(c)]
        if not g:
            continue
        advs = [v["advance"] for v in g]
        adv = max(set(advs), key=advs.count)          # the usual advance
        caps = [v for c, v in font["glyphs"].items() if v["w"] and chr(c).isupper() and c < 128]
        cap_h = max(v["y0"] + v["h"] for v in caps) - min(v["y0"] for v in caps) if caps else m["line_height"]
        out[label] = {"advance": adv, "per_line": SCREEN_W // adv,
                      "lines": (SCREEN_H + 1) // m["line_height"],
                      "cap_height": cap_h, "cap_lines": (SCREEN_H + 1) // (cap_h + 1)}
    return out


def markdown(fonts):
    out = ["# Fonts on the PixelMug S1", "",
           "Each font as MicroPyxel draws it: measured on the mug (by fontprobe) or built from",
           "`src/` (by `tools/mugfont.py`, which rewrites this file). Coordinates are relative to the",
           "`(x, y)` passed to `pyxel.text()`; `advance` is where the next character starts.",
           "Open `designer.html` to lay out text on a 32 x 16 screen with the real glyphs.", ""]
    for fid, f in fonts.items():
        m = metrics(f)
        if not m:
            out += ["## %s" % fid, "", "No visible glyphs.", ""]
            continue
        fit = fit_table(f)
        drawn = sorted(c for c, v in f["glyphs"].items() if v["w"])
        out += ["## %s (`%s`)" % (f["name"], fid), "",
                "- File: %s" % (f["file"] if f["file"] and f["file"] != "-" else "built in"),
                "- Glyphs drawn: %d (%d codes blank)" % (m["drawn"], m["blank"]),
                "- Ink rows: %d to %d below the text origin; line height %d" % (m["top"], m["bottom"] - 1, m["line_height"]),
                "- Advances: %s px; widest glyph %d px, tallest %d px" % (", ".join(map(str, m["advances"])), m["max_w"], m["max_h"]),
                ] + ["- On 32 x 16, %s characters (advance %d): %d per line; %d lines with descenders, "
                     "%d lines of capitals only (%d px tall, 1 px apart)" %
                     (k, v["advance"], v["per_line"], v["lines"], v["cap_lines"], v["cap_height"])
                     for k, v in fit.items()] + [
                "- Codes drawn: %s" % ranges(drawn),
                "- Sheet: [%s.png](%s.png)" % (fid, fid)]
        heights = {}
        for c, v in f["glyphs"].items():
            if v["w"]:
                heights.setdefault((v["y0"], v["h"]), []).append(chr(c))
        out += ["- Glyph boxes (top row, height: characters):"]
        for (y0, h), chars in sorted(heights.items()):
            sample = "".join(ch for ch in chars if ch.isprintable() and ch != "`")[:60]
            out.append("  - y %d, %d tall: `%s`" % (y0, h, sample))
        notes = []
        sp = f["glyphs"].get(32)
        if sp and sp["advance"] == 0:
            notes.append("**Space has zero width**: text() and text_width() treat it as 0 px, so "
                         "\"A B\" draws like \"AB\". (In this BDF the space is a glyph with no pixels; "
                         "MicroPyxel ignores its DWIDTH.) Position words separately.")
        for st in f["strings"]:
            mm = re.match(r"'A\\nB' x=\S+ y=(-?\d+)\.\.(-?\d+)", st)
            a = f["glyphs"].get(65)
            if mm and a:
                step = int(mm.group(2)) - (a["y0"] + a["h"] - 1)
                if PROBE_Y + int(mm.group(2)) >= SCREEN_H - 1:   # B ran off the screen
                    notes.append("Newline works: the next line starts at least %d px lower "
                                 "(the probe's second line was cut off by the screen)." % step)
                else:
                    notes.append("Newline works: the next line starts %d px lower." % step)
        out += ["- Note: " + n for n in notes]
        if f["strings"]:
            out += ["- Strings (lit x and y range):"] + ["  - %s" % s for s in f["strings"]]
        out.append("")
    return "\n".join(out) + "\n"


def ranges(codes):
    out, start, prev = [], None, None
    for c in codes:
        if start is None:
            start = prev = c
        elif c == prev + 1:
            prev = c
        else:
            out.append((start, prev))
            start = prev = c
    if start is not None:
        out.append((start, prev))
    return ", ".join("%d" % a if a == b else "%d-%d" % (a, b) for a, b in out)


def designer(fonts, path):
    data = {fid: {"name": f["name"],
                  "glyphs": {str(c): [v["advance"], v["x0"], v["y0"], v["w"], v["rows"]]
                             for c, v in f["glyphs"].items() if v["w"] or c == 32},
                  "kern": f.get("kerning", {})}
            for fid, f in fonts.items() if metrics(f)}
    with open(os.path.join(HERE, "designer.template.html"), encoding="utf-8") as fh:
        html = fh.read()
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(html.replace("/*FONTS*/{}", json.dumps(data, separators=(",", ":"))))
