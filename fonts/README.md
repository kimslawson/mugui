# Mug pixel fonts

Hand-tuned pixel fonts for the PixelMug's 32 × 16 display, with proportional spacing and
kerning (MicroPyxel's own font is fixed at 4 px per character), plus a font editor, a build
tool and a designer for laying out text on the mug. mugui draws its text in Mug Sans.

Where each font comes from, and its terms, is in [NOTICE.md](NOTICE.md). In short: Mug Sans,
Mug Moji and Mug LCD 5x7 are original work; Mug OEM is MicroPyxel's built-in font with two
letters redrawn; Fusion Pixel is TakWolf's, under the SIL Open Font License. Bubble's Bot
text fonts aren't included, but [`tools/bubble/`](tools/bubble) fetches them for your own use.

Specimens of every font, and what fits on the screen, are in [fonts.md](fonts.md). Open
[designer.html](designer.html) to type text onto a 32 × 16 mug in any of them.

The sources are in `src/` (all paths here are relative to this folder):

| Font | What |
| --- | --- |
| `mug-sans.json` | **Mug Sans**, an original design and mugui's font. Proportional: 5 px capitals, 4 px x-height, 1 px descenders, 1 px tracking; 1 px i l . , : ! ', 5 px M W m w, 3 px digits (they line up); ASCII plus • and 5 × 5 arrows ← ↑ → ↓ |
| `mug-oem.json` | MicroPyxel's built-in font as measured on the mug, monospaced, with surgical fixes (k, m). Candidates for more: w, N, G, R, $ |
| `mug-lcd57.json` | Monospaced 5×7 glyphs in a 6×8 cell, after the Hitachi HD44780 character LCD (A00 table): 5 characters and 2 lines on the mug. 0x5C is a backslash and 0x7E a tilde (the chip has ¥ and →) |
| `mug-moji.json` | 21 colour symbols, 7 × 7, at their Unicode code points (☕ ❤ ✓ ✗ ⚠ ★ ☀ ☁ ☂ ⚡ ❄ ♪ ☺ ✉ ⏰ ℹ ❓ ⊗ ⚙ 📅, and in the Private Use Area, where Unicode has nothing suitable: a mug without steam at U+E000, Labyrinth's maze at U+E001 and Mug Hero's note at U+E002), each with a one-colour version. Text fonts borrow them (see Colour symbols). The one-colour versions are also **mugui's dialog icons**: mugui reads them from this font (its `ICONS` names each one's character) |
| `mug-moji5.json` | The same symbols at 5 px tall (5 × 5, 4 × 5 for ⚡ ♪), the height of Mug Sans and Mug OEM capitals; same code points and palette, so either can be the fallback. mugui's icons are here at 5 × 5 too (`mugui.icon_rows(icon, size=5)`); its mug is Mug Hero's results cup |

## Edit

```sh
python3 editor/server.py      # http://127.0.0.1:8750
```

Paint pixels, change widths, advances and left bearings, set kerning pairs (click between
two letters in a preview to pick the pair), compare against another font, and see sample text
on a 32 × 16 mug and in full width. Save (⌘S) writes the source, rebuilds, and copies the
built fonts to where they're used: mugui's package, the apps and Holler's WebApp (through
`shared/mugui/sync.py`), or in the public mugui repo, the mugui package beside the fonts.

## Format

`<id>.json`: `metrics` (`cap`, `x_height`, `descent`, `line_height`, `tracking`, `space`),
`glyphs` keyed by character (`rows` of `#`/`.`, `y` = top row from the text origin, optional
`x` left bearing and `advance`), and `kerning` pairs (`"To": -1` pulls `o` 1 px toward `T`).
Advance defaults to width + tracking.

## Build and use

`python3 tools/mugfont.py` builds every font into `build/`: `<id>.mugfont.json` for
mugui's text renderer and `<id>.bdf` for `pyxel.Font` (BDF can't carry kerning), plus the
catalogue entry and specimen sheet (`<id>.json`, `<id>.png`), `fonts.md` and the designer.
`python3 tools/mugfont.py mug-sans` builds just one; `--index` rebuilds only `fonts.md` and
`designer.html`.

On the mug, `mugtext.py` (beside the `mugui` package) draws them. Copy it and the
`.mugfont.json` files you use into your app's `mpy/` folder (fonts under `mpy/fonts/`):

```python
import mugtext
sans = mugtext.Font("fonts/mug-sans.mugfont.json")
sans.text(1, 1, "Hello, mug!", 7)      # y = top of the capitals
sans.width("Hello, mug!")              # 35
```

mugui needs no font files of its own: the `mugui` package carries Mug Sans, and an app's
own `fonts/mug-sans.mugfont.json` wins if it has one.

## Colour styles

The glyphs stay one colour; `mugtext` colours them as it draws:

```python
rain = mugtext.palette(mugtext.RAINBOW, 200)             # palette slots 200-205
sunset = mugtext.gradient(0xFFE14A, 0xFF4D4D, 210, 6)    # 6 rows, top to bottom

sans.text(1, 1, "Rainbow", rain)                          # per character (spaces skipped)
sans.text(1, 1, "Sunset", 7, rows=sunset)                 # per pixel row: a gradient
sans.text(1, 1, "Outline", 7, outline=1)                  # 1-px ring, for busy backgrounds
sans.text(1, 1, "Shadow", 7, shadow=5)                    # 1-px drop shadow, down-right
sans.text(1, 1, "Blink", lambda i, ch, row: 7 if i != 2 or blink_on else 0)
```

A function gets the character number, the character and the pixel row (0-5 from the line's
top), so it can do anything else (blinking, highlighting a word). Plain single-colour text
takes the fast path. The editor's previews have a style picker (solid, rainbow, gradient,
rainbow rows, outline, shadow, busy background); fontlab shows each style on the mug.

## Colour symbols

`mug-moji` has a `palette` (letter → `RRGGBB`) and, per glyph, `colours` rows (palette
letters, `.` off) next to `rows`, which stay the one-colour version. In the editor, a font
with a palette gets a **Pixels | Colour** switch: Colour paints palette letters (and lights
the matching one-colour pixel), Pixels edits the one-colour version on its own, and
*Mono from colour* re-derives it. The palette is editable under Metrics. Previews of the text
fonts show the symbols inline (tick *one-colour symbols* to see the fallback, styled).

On the mug, give a text font Mug Moji as its fallback; the symbols share the text's baseline:

```python
moji = mugtext.Font("fonts/mug-moji.mugfont.json")      # palette slots 224-234
sans = mugtext.Font("fonts/mug-sans.mugfont.json", fallback=moji)
sans.text(1, 1, "\u2615 120 mg", 7)                    # in colour
sans.text(1, 1, "\u2615 120 mg", rain, mono=True)      # one-colour, styled like text
```

`mugfont.py` writes a colour sheet (`../mug-moji-colour.png`) next to the usual one.

Antialiasing was tried (grey partial pixels seeded from the glyphs) and dropped: it read as
noise, not smoother curves, at this size.
