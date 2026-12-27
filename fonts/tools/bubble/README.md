# Bubble's Bot text fonts

When a Bubble Bot calls `talPrintText`, Bubble's text service draws the text in one of
three sizes (SMALL, MEDIUM, LARGE) and sends the mug a small font file holding just
those characters. These two scripts fetch each size whole and turn it into fonts you can
use on the mug, in a MicroPython app's own `pyxel.Font` or mugtext.

The fonts belong to Bubble (Jeejio), so they aren't in this repository. Fetch them for
your own use, and keep them out of public repositories. Git here ignores everything these
scripts write: `fonts/bubble/` and `fonts/src/bot-*`.

## Get them

Needs Node.js 18 or newer and Python 3. Paths are from the `fonts` folder:

```sh
cd tools/bubble && npm install && cd ../..   # once: Bubble's Bot SDK, from npm
node tools/bubble/fetch.mjs                  # bubble/cache/{small,medium,large}.bin
python3 tools/bubble/decode.py               # bubble/bot-{small,medium,large}.bdf
```

That's all a MicroPython app needs: put a `.bdf` in its `mpy/` folder and load it with
`pyxel.Font("bot-small.bdf")`. A blank space would otherwise get zero width (MicroPyxel
gives glyphs with no pixels none), so the decoder gives it a 1 × 1 blank bitmap.

To use them with mugtext, and see them in `designer.html` and `fonts.md`, write them as
mug font sources too and build:

```sh
python3 tools/bubble/decode.py --source      # also src/bot-*.json
python3 tools/mugfont.py                     # build/bot-*.mugfont.json, the catalogue, the designer
```

Rebuilding adds them to `designer.html` and `fonts.md`, so don't commit those two files
afterwards in a public fork. `git checkout designer.html fonts.md` puts them back.

## What they are

| Size | Capitals | Advance | Lowercase |
|---|---|---|---|
| SMALL | 3 × 6 | 4 px | real lowercase |
| MEDIUM | 4 × 7 | 5 px | real lowercase |
| LARGE | 5 × 8 | 6 px | real lowercase |

The fetcher asks the Bot SDK for every printable ASCII character (codes 33 to 126) in
white. The files carry no colour: `talPrintText` colours the text itself. The format is
described in `decode.py`.

Checked on 2026-12-27: decoded and built this way, every glyph's bitmap, horizontal
position and advance matched a glyph-by-glyph measurement of the same fonts drawn by
MicroPyxel on a PixelMug S1.
