# mugtext: proportional, kerned pixel text for the PixelMug.
#
#   font = mugtext.Font("fonts/mug-sans.mugfont.json")
#   font.text(x, y, "Hello, mug!", colour)   # y = top of the capitals
#   w = font.width("Hello, mug!")            # pixels, without trailing space
#
# Colour styles (the glyphs stay one colour; the renderer colours them):
#
#   col=7                          one colour (a palette index)
#   col=(2, 3, 4)                  per character, cycling (spaces don't count)
#   col=lambda i, ch, row: ...     anything else: i = character number,
#                                  row = pixel row from the line's top (0-5);
#                                  e.g. blink by checking the time
#   rows=(2, 3, 4, 5, 6, 7)        per pixel row: a vertical gradient (wins over col)
#   outline=1                      1-px ring around the letters (8 neighbours)
#   shadow=1                       1-px drop shadow, down and right
#
# Palette helpers put colours in free palette slots and return the indices:
#   mugtext.palette([0xFF0000, ...], base)          -> (base, base + 1, ...)
#   mugtext.gradient(0xFFE14A, 0xFF4D4D, base, 6)   -> 6 indices, top to bottom
#   mugtext.RAINBOW                                 red, orange, yellow, green, blue, purple
#
# An outline or shadow adds 1 px around the text (the shadow only right and
# below); width() doesn't count it.
#
# Colour symbols: load mug-moji and hand it to a text font as its fallback;
# characters the text font lacks come from mug-moji, sharing its baseline:
#
#   moji = mugtext.Font("fonts/mug-moji.mugfont.json")   # palette slots 224-234
#   sans = mugtext.Font("fonts/mug-sans.mugfont.json", fallback=moji)
#   sans.text(1, 1, "\u2615 120 mg", 7)                  # coffee cup in colour
#   sans.text(1, 1, "\u2615 120 mg", 7, mono=True)       # one-colour version
#
# Fonts come from shared/fonts/src/*.json via shared/fonts/tools/mugfont.py,
# which writes the .mugfont.json files this reads. Characters a font lacks
# advance by its space width. "\n" starts a new line (line height from the
# font). Draws with pset, so it respects pyxel.clip() and works in mugsim.
#
# Canonical copy: shared/mugui/mugtext.py; shared/mugui/sync.py copies it.

import json

import micropyxel as pyxel

RAINBOW = (0xFF4D4D, 0xFF9A3C, 0xFFE14A, 0x5CE065, 0x4FB7FF, 0xB57BFF)
_AROUND = ((-1, -1), (0, -1), (1, -1), (-1, 0), (1, 0), (-1, 1), (0, 1), (1, 1))


def palette(colours, base):
    """Puts colours (0xRRGGBB) in palette slots base.. and returns their indices."""
    pyxel.set_palette(list(colours), base)
    return tuple(range(base, base + len(colours)))


def gradient(top, bottom, base, n=6):
    """n colours from top to bottom (0xRRGGBB), in slots base..; returns the indices."""
    cols = []
    for i in range(n):
        f = i / (n - 1) if n > 1 else 0
        c = 0
        for shift in (16, 8, 0):
            a, b = (top >> shift) & 255, (bottom >> shift) & 255
            c |= int(a + (b - a) * f + 0.5) << shift
        cols.append(c)
    return palette(cols, base)


class Font:
    def __init__(self, path, fallback=None, palette_base=224):
        """fallback: another Font for characters this one lacks (e.g. mug-moji),
        drawn baseline-aligned. palette_base: where a colour font puts its
        palette (mug-moji: 11 slots)."""
        with open(path) as fh:
            d = json.load(fh)
        self.line_height = d["lh"]
        self.space = d["sp"]
        self.cap = d.get("cap", 5)
        self.kern = d.get("k", {})
        self.fallback = fallback
        self.glyphs = {}
        for ch, (adv, x0, y0, w, rows) in d["g"].items():
            px = []
            for ry, bits in enumerate(rows):
                for rx in range(w):
                    if (bits >> (w - 1 - rx)) & 1:
                        px.append((x0 + rx, y0 + ry))
            self.glyphs[ch] = (adv, tuple(px))
        self.colour = {}                 # colour glyphs: (dx, dy, palette index)
        if d.get("pal"):
            idx = palette(d["pal"], palette_base)
            for ch, flat in d.get("c", {}).items():
                self.colour[ch] = tuple((flat[i], flat[i + 1], idx[flat[i + 2]])
                                        for i in range(0, len(flat), 3))

    def _find(self, ch):
        """(font, glyph, dy): this font's glyph, else the fallback's, shifted so
        both fonts share a baseline; (self, None, 0) if neither has it."""
        g = self.glyphs.get(ch)
        if g is not None or self.fallback is None:
            return self, g, 0
        fb = self.fallback
        g = fb.glyphs.get(ch)
        if g is None:
            return self, None, 0
        return fb, g, self.cap - fb.cap

    def advance(self, s, i):
        font, g, _ = self._find(s[i])
        adv = g[0] if g else self.space
        if i + 1 < len(s) and font is self:
            adv += self.kern.get(s[i:i + 2], 0)
        return adv

    def width(self, s):
        """Width in pixels of the widest line, from the first ink to the last."""
        best = 0
        for line in s.split("\n"):
            w = 0
            for i in range(len(line)):
                w += self.advance(line, i)
            if line:
                _, g, _ = self._find(line[-1])
                if g and g[1]:
                    w -= g[0] - (max(p[0] for p in g[1]) + 1)   # trim the last glyph's spacing
            best = max(best, w)
        return best

    def ink(self, x, y, s):
        """The pixels s would light, as [(x, y)], without drawing (one colour:
        colour glyphs give their one-colour shapes). For blending with what's
        underneath, fading, or hit tests."""
        out = []
        cx, top = x, y
        for i in range(len(s)):
            ch = s[i]
            if ch == "\n":
                cx, top = x, top + self.line_height
                continue
            _, g, dy0 = self._find(ch)
            if g:
                for dx, dy in g[1]:
                    out.append((cx + dx, top + dy0 + dy))
            cx += self.advance(s, i)
        return out

    def text(self, x, y, s, col, rows=None, outline=None, shadow=None, mono=False):
        """Draws s with its capitals' top at y; returns the x after the last
        character. See the top of this file for col, rows, outline and shadow.
        Colour glyphs (from a colour font, own or fallback) keep their colours
        unless mono=True, which draws their one-colour versions in col."""
        plain = isinstance(col, int) and rows is None and outline is None and shadow is None
        pixels = []                 # (x, y, colour) unless plain
        cx, top, n = x, y, 0
        per_char = isinstance(col, (list, tuple))
        fn = col if callable(col) else None
        for i in range(len(s)):
            ch = s[i]
            if ch == "\n":
                cx, top = x, top + self.line_height
                continue
            font, g, dy0 = self._find(ch)
            if g:
                coloured = None if mono else font.colour.get(ch)
                if coloured:
                    for dx, dy, pc in coloured:
                        if plain:
                            pyxel.pset(cx + dx, top + dy0 + dy, pc)
                        else:
                            pixels.append((cx + dx, top + dy0 + dy, pc))
                else:
                    c = col[n % len(col)] if per_char else col
                    for dx, dy in g[1]:
                        if plain:
                            pyxel.pset(cx + dx, top + dy0 + dy, col)
                            continue
                        row = dy0 + dy
                        if rows is not None:
                            pc = rows[min(max(row, 0), len(rows) - 1)]
                        elif fn is not None:
                            pc = fn(n, ch, row)
                        else:
                            pc = c
                        pixels.append((cx + dx, top + row, pc))
            if ch != " ":
                n += 1
            cx += self.advance(s, i)
        if plain:
            return cx
        if outline is not None or shadow is not None:
            lit = set((px, py) for px, py, _ in pixels)
            if outline is not None:
                done = set()
                for px, py, _ in pixels:
                    for ox, oy in _AROUND:
                        q = (px + ox, py + oy)
                        if q not in lit and q not in done:
                            done.add(q)
                            pyxel.pset(q[0], q[1], outline)
            if shadow is not None:
                for px, py, _ in pixels:
                    if (px + 1, py + 1) not in lit:
                        pyxel.pset(px + 1, py + 1, shadow)
        for px, py, pc in pixels:
            pyxel.pset(px, py, pc)
        return cx
