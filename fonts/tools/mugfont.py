#!/usr/bin/env python3
"""Mug pixel fonts: load the editable sources and build everything else.

Source: src/<id>.json (paths here are relative to the fonts folder)

    {
      "id": "mug-sans", "name": "Mug Sans", "version": 1,
      "metrics": {"cap": 5, "x_height": 4, "descent": 1, "line_height": 7,
                  "tracking": 1, "space": 2},
      "glyphs": {"A": {"rows": [".#.", "#.#", "###", "#.#", "#.#"], "y": 0}, ...},
      "kerning": {"T.": -1, ...}
    }

Rows are drawn with "#" (lit) and "." (off), all the same width. A colour
font (like mug-moji) also has a "palette" ({"r": "FF4D4D", ...}) and glyphs
may carry "colours": rows the size of "rows", one palette letter per lit
pixel ("." = off). "rows" stays the one-colour fallback. "y" is the
top row relative to the text origin (0 = top of the capitals; the baseline is
under row cap - 1; descenders reach row cap). "x" (default 0) shifts the glyph
right. "advance" (default: width + tracking) is where the next character
starts. Kerning adds to the advance of the first character of a pair.

Build (python3 tools/mugfont.py [ID ...]) writes, per font:
  build/<id>.mugfont.json   compact data for mugui's text renderer
                            (proportional + kerning) on the mug
  build/<id>.bdf            for pyxel.Font (no kerning in BDF)
  <id>.json / <id>.png      catalogue entry and specimen sheet
and rebuilds designer.html and fonts.md with every font.
`python3 tools/mugfont.py --index` rebuilds only those two.
"""

import glob
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
FONTS = os.path.dirname(HERE)
SRC = os.path.join(FONTS, "src")
BUILD = os.path.join(FONTS, "build")
sys.path.insert(0, HERE)                      # catalogue.py, beside this file


def load(fid):
    with open(os.path.join(SRC, fid + ".json"), encoding="utf-8") as fh:
        font = json.load(fh)
    check(font)
    return font


def save(font):
    check(font)
    path = os.path.join(SRC, font["id"] + ".json")
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(dumps(font))
    return path


def dumps(font):
    """JSON with one glyph per line, so diffs stay readable."""
    lines = ["{"]
    for k in ("id", "name", "version", "description"):
        if k in font:
            lines.append("  %s: %s," % (json.dumps(k), json.dumps(font[k], ensure_ascii=False)))
    lines.append('  "metrics": %s,' % json.dumps(font["metrics"]))
    if "palette" in font:
        lines.append('  "palette": %s,' % json.dumps(font["palette"]))
    lines.append('  "glyphs": {')
    items = sorted(font["glyphs"].items(), key=lambda kv: ord(kv[0]))
    for n, (ch, g) in enumerate(items):
        lines.append("    %s: %s%s" % (json.dumps(ch, ensure_ascii=False),
                                       json.dumps(g, ensure_ascii=False), "," if n < len(items) - 1 else ""))
    lines.append("  },")
    kern = sorted(font.get("kerning", {}).items())
    lines.append('  "kerning": {%s}' % ", ".join("%s: %d" % (json.dumps(k, ensure_ascii=False), v)
                                                for k, v in kern))
    lines.append("}")
    return "\n".join(lines) + "\n"


def check(font):
    m = font["metrics"]
    for k in ("cap", "x_height", "descent", "line_height", "tracking", "space"):
        if k not in m:
            raise ValueError("%s: metrics.%s missing" % (font["id"], k))
    for ch, g in font["glyphs"].items():
        if len(ch) != 1:
            raise ValueError("%s: glyph key %r is not one character" % (font["id"], ch))
        rows = g.get("rows", [])
        if rows and len({len(r) for r in rows}) != 1:
            raise ValueError("%s: glyph %r rows differ in width" % (font["id"], ch))
        if any(set(r) - set("#.") for r in rows):
            raise ValueError("%s: glyph %r rows may only use # and ." % (font["id"], ch))
        cols = g.get("colours")
        if cols is not None:
            if len(cols) != len(rows) or any(len(c) != len(r) for c, r in zip(cols, rows)):
                raise ValueError("%s: glyph %r colours aren't the size of its rows" % (font["id"], ch))
            bad = set("".join(cols)) - set(font.get("palette", {})) - {"."}
            if bad:
                raise ValueError("%s: glyph %r uses colours not in the palette: %s" % (font["id"], ch, bad))
    for pair in font.get("kerning", {}):
        if len(pair) != 2:
            raise ValueError("%s: kerning pair %r is not two characters" % (font["id"], pair))


def width(g):
    return len(g["rows"][0]) if g.get("rows") else 0


def advance(font, ch):
    g = font["glyphs"].get(ch)
    if g is None:
        return font["metrics"]["space"] + font["metrics"]["tracking"]
    if "advance" in g:
        return g["advance"]
    if ch == " ":
        return font["metrics"]["space"]
    return g.get("x", 0) + width(g) + font["metrics"]["tracking"]


def ink(g):
    """(x0, y0, w, h, rows) of the lit pixels, trimmed; w = h = 0 if blank."""
    rows = g.get("rows", [])
    pts = [(x, y) for y, r in enumerate(rows) for x, c in enumerate(r) if c == "#"]
    if not pts:
        return 0, 0, 0, 0, []
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    x0, y0, x1, y1 = min(xs), min(ys), max(xs), max(ys)
    out = [r[x0:x1 + 1].replace("#", "1").replace(".", "0") for r in rows[y0:y1 + 1]]
    return g.get("x", 0) + x0, g.get("y", 0) + y0, x1 - x0 + 1, y1 - y0 + 1, out


def text_width(font, s):
    """Pixels from the text origin to the last lit pixel (as mugtext.Font.width)."""
    w = 0
    for i, ch in enumerate(s):
        w += advance(font, ch) + (font.get("kerning", {}).get(s[i:i + 2], 0) if i + 1 < len(s) else 0)
    if s:
        g = font["glyphs"].get(s[-1])
        x0, _, iw, _, _ = ink(g) if g else (0, 0, 0, 0, [])
        if iw:
            w -= advance(font, s[-1]) - (x0 + iw)
    return w


# ---- outputs ----

def to_device(font):
    """Compact JSON for mugui's renderer: per glyph [advance, x, y, w, row bitmasks]."""
    g = {}
    for ch, gl in font["glyphs"].items():
        x0, y0, w, h, rows = ink(gl)
        g[ch] = [advance(font, ch), x0, y0, w, [int(r, 2) for r in rows]]
    m = font["metrics"]
    out = {"id": font["id"], "lh": m["line_height"], "sp": m["space"] + m["tracking"],
           "cap": m["cap"], "g": g, "k": font.get("kerning", {})}
    if font.get("palette"):
        keys = list(font["palette"])
        out["pal"] = [int(font["palette"][k], 16) for k in keys]
        c = {}
        for ch, gl in font["glyphs"].items():
            if gl.get("colours"):
                flat = []
                for ry, r in enumerate(gl["colours"]):
                    for rx, letter in enumerate(r):
                        if letter != ".":
                            flat += [gl.get("x", 0) + rx, gl.get("y", 0) + ry, keys.index(letter)]
                c[ch] = flat
        out["c"] = c
    return out


def to_catalogue(font):
    glyphs = {}
    for ch, gl in font["glyphs"].items():
        x0, y0, w, h, rows = ink(gl)
        glyphs[ord(ch)] = {"char": ch, "advance": advance(font, ch), "x0": x0, "y0": y0,
                           "w": w, "h": h, "rows": rows}
    return {"id": font["id"], "name": font["name"], "file": "src/%s.json" % font["id"],
            "glyphs": glyphs, "strings": [], "kerning": font.get("kerning", {}),
            "line_height": font["metrics"]["line_height"]}


def to_bdf(font):
    m = font["metrics"]
    base = m["cap"]                                 # baseline under row cap - 1
    items = sorted(font["glyphs"].items(), key=lambda kv: ord(kv[0]))
    maxw = max([width(g) for _, g in items] + [1])
    lines = ["STARTFONT 2.1",
             "FONT -Mug-%s-Medium-R-Normal--%d-%d0-75-75-P-0-ISO10646-1" % (
                 font["name"].replace(" ", ""), m["cap"] + m["descent"], m["cap"] + m["descent"]),
             "SIZE %d 75 75" % (m["cap"] + m["descent"]),
             "FONTBOUNDINGBOX %d %d 0 %d" % (maxw, m["cap"] + m["descent"], -m["descent"]),
             "COMMENT Built from src/%s.json; kerning isn't in BDF" % font["id"],
             "STARTPROPERTIES 3",
             'FAMILY_NAME "%s"' % font["name"],
             "FONT_ASCENT %d" % m["cap"], "FONT_DESCENT %d" % m["descent"],
             "ENDPROPERTIES", "CHARS %d" % len(items)]
    for ch, g in items:
        x0, y0, w, h, rows = ink(g)
        if not w:                                   # MicroPyxel gives empty glyphs 0 width
            x0, y0, w, h, rows = 0, base - 1, 1, 1, ["0"]
        adv = advance(font, ch)
        lines += ["STARTCHAR U+%04X" % ord(ch), "ENCODING %d" % ord(ch),
                  "SWIDTH %d 0" % (adv * 1000 // (m["cap"] + m["descent"])), "DWIDTH %d 0" % adv,
                  "BBX %d %d %d %d" % (w, h, x0, base - (y0 + h)), "BITMAP"]
        nb = (w + 7) // 8
        lines += ["%0*X" % (nb * 2, int(r.ljust(nb * 8, "0"), 2)) for r in rows]
        lines.append("ENDCHAR")
    lines.append("ENDFONT")
    return "\n".join(lines) + "\n"


def build(fids=None):
    import catalogue
    os.makedirs(BUILD, exist_ok=True)
    fids = fids or sorted(os.path.basename(p)[:-5] for p in glob.glob(os.path.join(SRC, "*.json")))
    for fid in fids:
        font = load(fid)
        with open(os.path.join(BUILD, fid + ".mugfont.json"), "w", encoding="utf-8") as fh:
            json.dump(to_device(font), fh, separators=(",", ":"), ensure_ascii=False)
        with open(os.path.join(BUILD, fid + ".bdf"), "w", encoding="utf-8") as fh:
            fh.write(to_bdf(font))
        cat = to_catalogue(font)
        with open(os.path.join(FONTS, fid + ".json"), "w", encoding="utf-8") as fh:
            json.dump(cat, fh, indent=1, ensure_ascii=False)
        builtin = load_catalogue("builtin")
        catalogue.sheet(cat, builtin, os.path.join(FONTS, fid + ".png"))
        if font.get("palette"):
            colour_sheet(font, builtin, os.path.join(FONTS, fid + "-colour.png"))
        print("built %s: %d glyphs, %d kerning pairs" % (fid, len(font["glyphs"]), len(font.get("kerning", {}))))
    rebuild_index()


def colour_sheet(font, label_font, path, scale=8, per_row=8):
    """Colour glyphs at 8x on black, each labelled with its code point (hex)."""
    import catalogue
    pal = {k: int(v, 16) for k, v in font["palette"].items()}
    items = [(ch, g) for ch, g in sorted(font["glyphs"].items(), key=lambda kv: ord(kv[0])) if g.get("rows")]
    gw = max(len(g["rows"][0]) for _, g in items)
    gh = max(len(g["rows"]) + g.get("y", 0) for _, g in items)
    cw, ch_ = gw * scale + 10, gh * scale + 26
    W, H = per_row * cw + 8, ((len(items) + per_row - 1) // per_row) * ch_ + 8
    img = [[0x111317] * W for _ in range(H)]

    def rect(x, y, w, h, c):
        for yy in range(max(0, y), min(H, y + h)):
            for xx in range(max(0, x), min(W, x + w)):
                img[yy][xx] = c
    lg = label_font["glyphs"] if label_font else {}
    for n, (ch, g) in enumerate(items):
        ox, oy = 4 + (n % per_row) * cw + 5, 4 + (n // per_row) * ch_ + 4
        layer = g.get("colours") or [r.replace("#", "W") for r in g["rows"]]
        for ry, r in enumerate(layer):
            for rx, letter in enumerate(r):
                c = pal.get(letter, 0xF2F2F2) if letter != "." else 0x1C1F25
                rect(ox + rx * scale, oy + (g.get("y", 0) + ry) * scale, scale - 1, scale - 1, c)
        x = ox
        for c in "%X" % ord(ch):
            gl = lg.get(ord(c))
            if gl:
                for ry, r in enumerate(gl["rows"]):
                    for rx, bit in enumerate(r):
                        if bit == "1":
                            rect(x + (gl["x0"] + rx) * 2, oy + gh * scale + 6 + (gl["y0"] + ry) * 2, 2, 2, 0x8A93A6)
            x += 8
    catalogue.write_png(path, img, W, H)


def load_catalogue(fid):
    path = os.path.join(FONTS, fid + ".json")
    if not os.path.exists(path):
        return None
    with open(path, encoding="utf-8") as fh:
        f = json.load(fh)
    f["glyphs"] = {int(k): v for k, v in f["glyphs"].items()}
    return f


def rebuild_index():
    """designer.html and fonts.md from every catalogue file (measured and built)."""
    import catalogue
    fonts = {}
    for p in sorted(glob.glob(os.path.join(FONTS, "*.json"))):
        fid = os.path.basename(p)[:-5]
        f = load_catalogue(fid)
        if f and "glyphs" in f:
            fonts[fid] = f
    catalogue.designer(fonts, os.path.join(FONTS, "designer.html"))
    with open(os.path.join(FONTS, "fonts.md"), "w", encoding="utf-8") as fh:
        fh.write(catalogue.markdown(fonts))


if __name__ == "__main__":
    if sys.argv[1:] == ["--index"]:      # only designer.html and fonts.md, from the catalogue files
        rebuild_index()
    else:
        build(sys.argv[1:] or None)
