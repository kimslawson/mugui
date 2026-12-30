# Fonts on the PixelMug S1

Each font as MicroPyxel draws it: measured on the mug (by fontprobe) or built from
`src/` (by `tools/mugfont.py`, which rewrites this file). Coordinates are relative to the
`(x, y)` passed to `pyxel.text()`; `advance` is where the next character starts.
Open `designer.html` to lay out text on a 32 x 16 screen with the real glyphs.

## MicroPyxel built-in (`builtin`)

- File: built in
- Glyphs drawn: 95 (161 codes blank)
- Ink rows: 0 to 5 below the text origin; line height 7
- Advances: 4 px; widest glyph 3 px, tallest 6 px
- On 32 x 16, latin characters (advance 4): 8 per line; 2 lines with descenders, 2 lines of capitals only (5 px tall, 1 px apart)
- Codes drawn: 33-127
- Sheet: [builtin.png](builtin.png)
- Glyph boxes (top row, height: characters):
  - y 0, 2 tall: `"'^~`
  - y 0, 5 tall: `!#$%&()*/0123456789<>?@ABCDEFGHIJKLMNOPQRSTUVWXYZ[\]bdfhiklt`
  - y 0, 6 tall: `j`
  - y 1, 3 tall: `+:=`
  - y 1, 4 tall: `;acemnorsuvwxz`
  - y 1, 5 tall: `gpqy`
  - y 2, 1 tall: `-`
  - y 3, 2 tall: `,`
  - y 4, 1 tall: `._`
- Note: Newline works: the next line starts 6 px lower.
- Strings (lit x and y range):
  - 'AB' x=0..6 y=0..4
  - 'A B' x=0..10 y=0..4
  - 'A\nB' x=0..2 y=0..10
  - 'ab' x=0..6 y=0..4
  - 'Ag' x=0..6 y=0..5
  - '1.5' x=0..10 y=0..4
  - 'WWW' x=0..10 y=0..4
  - '|i|' x=1..9 y=0..4

## Fusion Pixel 10px Mono latin (`fusion-pixel-10`)

- File: fonts/fusion-pixel-10.bdf
- Glyphs drawn: 109 (1 codes blank)
- Ink rows: 1 to 9 below the text origin; line height 10
- Advances: 0, 5, 10 px; widest glyph 9 px, tallest 9 px
- On 32 x 16, latin characters (advance 5): 6 per line; 1 lines with descenders, 2 lines of capitals only (7 px tall, 1 px apart)
- On 32 x 16, wide characters (advance 10): 3 per line; 1 lines with descenders, 2 lines of capitals only (7 px tall, 1 px apart)
- Codes drawn: 33-126, 161, 223, 252, 12371, 12385, 12395, 12399, 12435, 20320, 22909, 45397, 49464, 50504, 50836, 54616
- Sheet: [fusion-pixel-10.png](fusion-pixel-10.png)
- Glyph boxes (top row, height: characters):
  - y 1, 8 tall: `요`
  - y 1, 9 tall: `$()/[\]{|}ちにはん你好녕세안하`
  - y 2, 2 tall: `"'^`
  - y 2, 7 tall: `!#%&0123456789?@ABCDEFGHIJKLMNOPQRSTUVWXYZbdfhikltßü`
  - y 2, 8 tall: `jこ`
  - y 3, 7 tall: `¡`
  - y 4, 2 tall: `~`
  - y 4, 5 tall: `*+:<>acemnorsuvwxz`
  - y 4, 6 tall: `;gpqy`
  - y 5, 3 tall: `=`
  - y 6, 1 tall: `-`
  - y 8, 1 tall: `.`
  - y 8, 2 tall: `,`
  - y 9, 1 tall: `_`
- Note: **Space has zero width**: text() and text_width() treat it as 0 px, so "A B" draws like "AB". (In this BDF the space is a glyph with no pixels; MicroPyxel ignores its DWIDTH.) Position words separately.
- Note: Newline works: the next line starts at least 4 px lower (the probe's second line was cut off by the screen).
- Strings (lit x and y range):
  - 'AB' x=0..8 y=2..8
  - 'A B' x=0..8 y=2..8
  - 'A\nB' x=0..3 y=2..12
  - 'ab' x=0..8 y=2..8
  - 'Ag' x=0..8 y=2..9
  - '1.5' x=1..13 y=2..8
  - 'WWW' x=0..13 y=2..8
  - '|i|' x=2..12 y=1..9

## Mug LCD 5x7 (`mug-lcd57`)

- File: src/mug-lcd57.json
- Glyphs drawn: 94 (1 codes blank)
- Ink rows: 0 to 6 below the text origin; line height 8
- Advances: 6 px; widest glyph 5 px, tallest 7 px
- On 32 x 16, latin characters (advance 6): 5 per line; 2 lines with descenders, 2 lines of capitals only (7 px tall, 1 px apart)
- Codes drawn: 33-126
- Sheet: [mug-lcd57.png](mug-lcd57.png)
- Glyph boxes (top row, height: characters):
  - y 0, 3 tall: `"'^`
  - y 0, 7 tall: `!#$%&()0123456789<>?@ABCDEFGHIJKLMNOPQRSTUVWXYZ[]bdfhijklt{|`
  - y 1, 5 tall: `*+/:\`
  - y 1, 6 tall: `;g`
  - y 2, 3 tall: `=~`
  - y 2, 5 tall: `acemnopqrsuvwxyz`
  - y 3, 1 tall: `-`
  - y 4, 3 tall: `,`
  - y 5, 2 tall: `.`
  - y 6, 1 tall: `_`

## Mug Moji (`mug-moji`)

- File: src/mug-moji.json
- Glyphs drawn: 23 (1 codes blank)
- Ink rows: 0 to 6 below the text origin; line height 8
- Advances: 3, 8 px; widest glyph 7 px, tallest 7 px
- On 32 x 16, wide characters (advance 8): 4 per line; 2 lines with descenders, 1 lines of capitals only (8 px tall, 1 px apart)
- Codes drawn: 8505, 8855, 9200, 9728-9730, 9733, 9749, 9786, 9834, 9881, 9888-9889, 9993, 10003, 10007, 10052, 10067, 10084, 57344-57346, 128197
- Sheet: [mug-moji.png](mug-moji.png)
- Glyph boxes (top row, height: characters):
  - y 0, 6 tall: `✓`
  - y 0, 7 tall: `ℹ⊗⏰☀☂★☕☺♪⚙⚠⚡✗❄❓❤📅`
  - y 1, 5 tall: `✉`
  - y 2, 4 tall: `☁`

## Mug Moji 5 (`mug-moji5`)

- File: src/mug-moji5.json
- Glyphs drawn: 23 (1 codes blank)
- Ink rows: 0 to 4 below the text origin; line height 6
- Advances: 3, 5, 6 px; widest glyph 5 px, tallest 5 px
- On 32 x 16, wide characters (advance 6): 5 per line; 2 lines with descenders, 2 lines of capitals only (6 px tall, 1 px apart)
- Codes drawn: 8505, 8855, 9200, 9728-9730, 9733, 9749, 9786, 9834, 9881, 9888-9889, 9993, 10003, 10007, 10052, 10067, 10084, 57344-57346, 128197
- Sheet: [mug-moji5.png](mug-moji5.png)
- Glyph boxes (top row, height: characters):
  - y 0, 4 tall: `☁`
  - y 0, 5 tall: `ℹ⊗⏰☀☂★☺♪⚙⚠⚡✓✗❄❓❤📅`
  - y 1, 4 tall: `☕✉`

## Mug OEM (`mug-oem`)

- File: src/mug-oem.json
- Glyphs drawn: 94 (1 codes blank)
- Ink rows: 0 to 5 below the text origin; line height 7
- Advances: 4 px; widest glyph 3 px, tallest 6 px
- On 32 x 16, latin characters (advance 4): 8 per line; 2 lines with descenders, 2 lines of capitals only (5 px tall, 1 px apart)
- Codes drawn: 33-126
- Sheet: [mug-oem.png](mug-oem.png)
- Glyph boxes (top row, height: characters):
  - y 0, 2 tall: `"'^~`
  - y 0, 5 tall: `!#$%&()*/0123456789<>?@ABCDEFGHIJKLMNOPQRSTUVWXYZ[\]bdfhiklt`
  - y 0, 6 tall: `j`
  - y 1, 3 tall: `+:=`
  - y 1, 4 tall: `;acemnorsuvwxz`
  - y 1, 5 tall: `gpqy`
  - y 2, 1 tall: `-`
  - y 3, 2 tall: `,`
  - y 4, 1 tall: `._`

## Mug Sans (`mug-sans`)

- File: src/mug-sans.json
- Glyphs drawn: 99 (1 codes blank)
- Ink rows: 0 to 5 below the text origin; line height 7
- Advances: 2, 3, 4, 5, 6 px; widest glyph 5 px, tallest 6 px
- On 32 x 16, latin characters (advance 4): 8 per line; 2 lines with descenders, 2 lines of capitals only (5 px tall, 1 px apart)
- On 32 x 16, wide characters (advance 6): 5 per line; 2 lines with descenders, 2 lines of capitals only (5 px tall, 1 px apart)
- Codes drawn: 33-126, 8226, 8592-8595
- Sheet: [mug-sans.png](mug-sans.png)
- Glyph boxes (top row, height: characters):
  - y 0, 2 tall: `"'^`
  - y 0, 5 tall: `!#$%&()/0123456789<>?@ABCDEFGHIJKLMNOPQRSTUVWXYZ[\]bdfhiklt{`
  - y 0, 6 tall: `j|`
  - y 1, 2 tall: `~`
  - y 1, 3 tall: `*+=`
  - y 1, 4 tall: `:acemnorsuvwxz`
  - y 1, 5 tall: `;gpqy`
  - y 2, 1 tall: `-`
  - y 2, 2 tall: `•`
  - y 4, 1 tall: `.`
  - y 4, 2 tall: `,`
  - y 5, 1 tall: `_`

