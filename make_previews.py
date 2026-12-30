#!/usr/bin/env python3
"""Render animated GIF previews of mugui dialogs, as they look on the mug.

    python3 make_previews.py            (from the mugui folder; needs ffmpeg)

Drives the real mugui package on a stand-in 32 x 16 screen that draws text
with the glyphs measured on the mug (fonts/builtin.json), scripts the tilts,
and has ffmpeg give each frame an LED look (round dots, unlit LEDs faintly
visible). Writes two sets with the same names: previews/*.gif in the built-in
font, and previews/mug-sans/*.gif in the proportional Mug Sans (mugtext).
"""

import json
import os
import subprocess
import sys
import types

HERE = os.path.dirname(os.path.abspath(__file__))
# The fonts: fonts/ in the public mugui repo, shared/fonts in the working repo.
FONTS = next(p for p in (os.path.join(HERE, "fonts"),
                         os.path.join(os.path.dirname(os.path.dirname(HERE)), "shared", "fonts"))
             if os.path.isdir(p))
OUT = os.path.join(HERE, "previews")
W, H = 32, 16
FPS = 25
LED = 14              # output pixels per LED
UNLIT = (0x17, 0x19, 0x1E)
BEZEL = "0x0B0C0E"

# ---- a stand-in micropyxel ----------------------------------------------

with open(os.path.join(FONTS, "builtin.json"), encoding="utf-8") as fh:
    GLYPHS = {int(k): v for k, v in json.load(fh)["glyphs"].items()}

fb = [[0] * W for _ in range(H)]
palette = {0: (0, 0, 0)}
clip_rect = [0, 0, W, H]


def _put(x, y, c):
    cx, cy, cw, ch = clip_rect
    if 0 <= x < W and 0 <= y < H and cx <= x < cx + cw and cy <= y < cy + ch:
        fb[y][x] = c


def cls(c):
    for row in fb:
        row[:] = [c] * W


def pset(x, y, c):
    _put(int(x), int(y), c)


def rect(x, y, w, h, c):
    for yy in range(int(y), int(y + h)):
        for xx in range(int(x), int(x + w)):
            _put(xx, yy, c)


def text(x, y, s, c, font=None):
    x, y = int(x), int(y)
    for ch in s:
        g = GLYPHS.get(ord(ch))
        if g:
            for ry, row in enumerate(g["rows"]):
                for rx, bit in enumerate(row):
                    if bit == "1":
                        _put(x + g["x0"] + rx, y + g["y0"] + ry, c)
            x += g["advance"]
        else:
            x += 4


def clip(x=None, y=None, w=None, h=None):
    clip_rect[:] = [0, 0, W, H] if x is None else [int(x), int(y), int(w), int(h)]


def set_palette(cols, start=0):
    for i, rgb in enumerate(cols):
        palette[start + i] = ((rgb >> 16) & 255, (rgb >> 8) & 255, rgb & 255)


px = types.ModuleType("micropyxel")
for f in (cls, pset, rect, text, clip, set_palette):
    setattr(px, f.__name__, f)
px.render_graphics = lambda: None
sys.modules["micropyxel"] = px
sys.path.insert(0, HERE)
import mugtext  # noqa: E402
import mugui  # noqa: E402

FONTS = (  # (folder under previews/, mugtext font or None for the built-in)
    ("", mugui.BUILTIN),
    ("mug-sans", mugtext.Font(os.path.join(FONTS, "build", "mug-sans.mugfont.json"))),
)

# ---- rendering ------------------------------------------------------------


def frame_bytes():
    out = bytearray()
    for row in fb:
        for c in row:
            out += bytes(palette.get(c, (0, 0, 0)) if c else UNLIT)
    return bytes(out)


def led_mask(path):
    """A grey PNG: white rounded dots on black, one per LED."""
    import struct
    import zlib
    w, h = W * LED, H * LED
    rows = []
    for y in range(h):
        row = bytearray()
        for x in range(w):
            u, v = x % LED, y % LED
            inside = 1 <= u <= LED - 2 and 1 <= v <= LED - 2
            corner = min(u - 1, LED - 2 - u) + min(v - 1, LED - 2 - v)
            row.append(255 if inside and corner >= 2 else 0)
        rows.append(b"\x00" + bytes(row))

    def chunk(t, d):
        return struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d) & 0xFFFFFFFF)
    with open(path, "wb") as fh:
        fh.write(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 0, 0, 0, 0))
                 + chunk(b"IDAT", zlib.compress(b"".join(rows), 9)) + chunk(b"IEND", b""))


def render(name, scenes, mask, folder="", font=None):
    """scenes: [(Dialog kwargs, seconds, {time: +1/-1 focus steps})]."""
    path = os.path.join(OUT, folder, name + ".gif")
    vf = ("[0:v]scale=iw*%d:ih*%d:flags=neighbor,format=gbrp[big];[1:v]format=gbrp[m];"
          "[big][m]blend=all_mode=multiply,"
          "pad=iw+48:ih+48:24:24:color=%s,split[a][b];[a]palettegen=reserve_transparent=0[p];"
          "[b][p]paletteuse=dither=none" % (LED, LED, BEZEL))
    ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
                           "-s", "%dx%d" % (W, H), "-r", str(FPS), "-i", "-", "-i", mask,
                           "-filter_complex", vf, "-loop", "0", path], stdin=subprocess.PIPE)
    frames = 0
    for kwargs, seconds, steps in scenes:
        d = mugui.Dialog(font=font, **kwargs)
        pending = sorted(steps.items())
        n = int(seconds * FPS)
        for i in range(n):
            t = i / FPS
            while pending and pending[0][0] <= t:
                d.step(pending.pop(0)[1])
            d.update(1.0 / FPS)
            d.draw()
            ff.stdin.write(frame_bytes())
            frames += 1
    ff.stdin.close()
    ff.wait()
    print("%-26s %4d frames, %5.1f s, %4d KB" % (os.path.join(folder, name + ".gif"), frames, frames / FPS,
                                                 os.path.getsize(path) // 1024))


# ---- captioned demos (used by apps' tools/make_demo.py) -----------------

CAPTION_H, CAPTION_SCALE = 46, 3
CAPTION_INK, CAPTION_BG = (0x9A, 0xA0, 0xAA), (0x0B, 0x0C, 0x0E)


def led_rgb(c):
    """An LED's look for colour c (0xRRGGBB): off shows the unlit grey; lit adds
    its light on top (a dim LED never looks darker than an off one)."""
    return bytes(u + ((c >> s & 255) * (255 - u) + 127) // 255 for u, s in zip(UNLIT, (16, 8, 0)))


def fb_pixels():
    """The stand-in frame buffer as {(x, y): 0xRRGGBB} (lit pixels only)."""
    out = {}
    for y, row in enumerate(fb):
        for x, c in enumerate(row):
            if c:
                r, g, b = palette.get(c, (0, 0, 0))
                if r or g or b:
                    out[x, y] = r << 16 | g << 8 | b
    return out


MOTION_PAD = 24        # extra room round the display when it tilts
MOTION_TURN = 0.4      # on-screen rotation per degree of tilt left/right
MOTION_TIP = 1.4       # on-screen tip back/forward per degree of tilt away/toward you
MOTION_EYE = 2.0       # viewing distance for that perspective, in display heights


def _by_frame(values):
    """An ffmpeg expression giving values[in] (in = the frame number): a binary
    tree of if(lt(in, ...)) over the runs where the value holds."""
    runs = []
    for i, v in enumerate(values):
        if not runs or runs[-1][1] != v:
            runs.append((i, v))

    def tree(lo, hi):
        if hi - lo == 1:
            return "%g" % runs[lo][1]
        mid = (lo + hi) // 2
        return "if(lt(in,%d),%s,%s)" % (runs[mid][0], tree(lo, mid), tree(mid, hi))
    return tree(0, len(runs))


def captioned_gif(frames, out, font, motion=False, tilt_step=1, audio=None):
    """Write a GIF from frames [({(x, y): 0xRRGGBB}, caption)], the display with
    the LED look and each caption under it in `font` (a mugtext.Font), scaled up.

    motion=True: frames are ({...}, caption, (pitch, roll)[, jolt]) and the display
    tilts with them, toned down: pitch (+ = rim to the left) turns it, roll (+ =
    rim away from you) tips it back in perspective. The tilt eases toward each
    frame's (pitch, roll) and settles exactly on it; jolt (degrees) is added
    unsmoothed, for shakes. Angles are kept whole so frames at the same tilt
    repeat exactly (much smaller GIFs); tilt_step rounds them coarser still.

    An out path ending in .mp4 writes a movie instead (H.264, twice the size,
    with `audio`, a WAV file, as its soundtrack if given)."""
    import math
    import tempfile
    pad = MOTION_PAD if motion else 0
    led_w = W * LED + 48 + 2 * pad
    cache = {}

    def caption(text):
        if text not in cache:
            s = CAPTION_SCALE
            img = [[CAPTION_BG] * led_w for _ in range(CAPTION_H)]
            x0, y0 = (led_w - font.width(text) * s) // 2, (CAPTION_H - 7 * s) // 2
            for x, y in font.ink(0, 0, text):
                for yy in range(s):
                    for xx in range(s):
                        img[y0 + y * s + yy][x0 + x * s + xx] = CAPTION_INK
            cache[text] = b"".join(bytes(p) for row in img for p in row)
        return cache[text]

    n = 0
    with tempfile.TemporaryDirectory() as tmp:
        mask, caps = os.path.join(tmp, "mask.png"), os.path.join(tmp, "captions.rgb")
        cmds = os.path.join(tmp, "motion.txt")
        led_mask(mask)
        tilt = ""
        if motion:   # the perspective is filled in below, once the frames are known
            tilt = (",pad=iw+{P2}:ih+{P2}:{P}:{P}:color={B},sendcmd=f='{C}',PERSPECTIVE,"
                    "rotate=angle=0:fillcolor={B}:bilinear=0").format(P=pad, P2=2 * pad, B=BEZEL, C=cmds)
        movie = out.endswith(".mp4")
        tail = ("scale=iw*2:ih*2:flags=neighbor,format=yuv420p[v]" if movie else
                "split[a][b];[a]palettegen=reserve_transparent=0[p];[b][p]paletteuse=dither=none")
        vf = ("[0:v]scale=iw*{L}:ih*{L}:flags=neighbor,format=gbrp[big];[1:v]format=gbrp[m];"
              "[big][m]blend=all_mode=multiply,pad=iw+48:ih+24:24:24:color={B}{T},format=gbrp[led];"
              "[2:v]format=gbrp[cap];[led][cap]vstack,{X}"
              ).format(L=LED, B=BEZEL, T=tilt, X=tail)
        lw, lh = W * LED + 48 + 2 * pad, H * LED + 24 + 2 * pad
        screens = []
        shown = [0.0, 0.0]
        tips = []           # per frame: the tipped display's corners (x0 y0 .. x3 y3)
        with open(caps, "wb") as cf, open(cmds, "w") as mf:
            for item in frames:
                screen, text = item[0], item[1]
                screens.append(b"".join(led_rgb(screen.get((x, y), 0)) for y in range(H) for x in range(W)))
                cf.write(caption(text))
                if motion:
                    for k in (0, 1):
                        shown[k] += (item[2][k] - shown[k]) * 0.5
                        if abs(item[2][k] - shown[k]) < 0.5:
                            shown[k] = float(item[2][k])
                    pitch = round((shown[0] + (item[3] if len(item) > 3 else 0)) / tilt_step) * tilt_step
                    roll = round(shown[1] / tilt_step) * tilt_step
                    # The display as a plane tipped about its middle row by `a`
                    # (top edge away from you for + roll), seen from MOTION_EYE
                    # heights away: the far edge shrinks and the height foreshortens.
                    a = math.radians(roll * MOTION_TIP)
                    eye = MOTION_EYE * lh
                    corners = []
                    for u, v in ((-1, 1), (1, 1), (-1, -1), (1, -1)):     # TL, TR, BL, BR (v up)
                        y = v * lh / 2.0
                        depth = eye + y * math.sin(a)
                        k = eye / depth
                        corners.append((lw / 2.0 + u * lw / 2.0 * k, lh / 2.0 - y * math.cos(a) * k))
                    tips.append(tuple(round(c[j], 1) for c in corners for j in (0, 1)))
                    # Rotation takes commands as it runs; perspective doesn't (its
                    # corners become per-frame expressions below).
                    mf.write("%.4f [enter] rotate angle %.4f;\n" % (n / FPS, -math.radians(pitch * MOTION_TURN)))
                n += 1
        if motion:
            vf = vf.replace("PERSPECTIVE", "perspective=" + ":".join(
                "%s%d='%s'" % ("xy"[k % 2], k // 2, _by_frame([t[k] for t in tips]))
                for k in range(8)) + ":sense=destination:eval=frame")
        script = os.path.join(tmp, "filters.txt")
        with open(script, "w") as fh:
            fh.write(vf)
        ff = subprocess.Popen(
            ["ffmpeg", "-v", "error", "-y",
             "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "%dx%d" % (W, H), "-r", str(FPS), "-i", "-",
             "-i", mask,
             "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "%dx%d" % (led_w, CAPTION_H), "-r", str(FPS),
             "-i", caps] + (["-i", audio] if audio else []) + ["-filter_complex_script", script]
            + (["-map", "[v]", "-c:v", "libx264", "-crf", "20", "-preset", "slow", "-movflags", "+faststart"]
               + (["-map", "3:a", "-c:a", "aac", "-b:a", "128k", "-shortest"] if audio else [])
               if movie else ["-loop", "0"]) + [out], stdin=subprocess.PIPE)
        for s in screens:
            ff.stdin.write(s)
        ff.stdin.close()
        ff.wait()
    print("wrote %s: %d frames, %.1f s, %d KB" % (out, n, n / FPS, os.path.getsize(out) // 1024))


RED, ORANGE, YELLOW, GREEN, BLUE, PURPLE, PINK = (0xFF3B5C, 0xFF8C1A, 0xFFE135, 0x2ECC40,
                                                  0x2D7DFF, 0x9B4DFF, 0xFF4D6D)

ERASE = (dict(title="Erase?", buttons=("No", "Yes"), icon="warning", accent=RED),
         4.0, {1.3: 1, 2.7: -1})
DELETE = (dict(title="Delete every drawing?", buttons=("No", "Yes"), icon="question", accent=ORANGE),
          12.0, {4.0: 1, 8.0: -1})
REFILL = (dict(title="Refill?", buttons=("Coffee", "Tea", "Espresso", "Water", "Cancel"),
               icon="mug", accent=BLUE),
          10.5, {1.0: 1, 2.0: 1, 3.0: 1, 4.0: 1, 6.0: -1, 7.0: -1, 8.0: -1, 9.0: -1})
NOICON = (dict(title="No icon here, just a long question?", buttons=("Hmm", "Sure"), icon=None,
               accent=PURPLE),
          17.0, {5.0: 1, 11.0: -1})
ICONS = [
    (dict(title="Saved", buttons=("OK",), icon="ok", accent=GREEN), 1.6, {}),
    (dict(title="Oops", buttons=("OK",), icon="error", accent=RED), 1.6, {}),
    (dict(title="Info", buttons=("Got it",), icon="info", accent=BLUE), 1.6, {}),
    (dict(title="Really?", buttons=("No", "Yes"), icon="question", accent=ORANGE,
          pause_s=0.4), 1.6, {0.8: 1}),
    (dict(title="Careful", buttons=("OK",), icon="warning", accent=YELLOW, pause_s=0.4), 1.6, {}),
    (dict(title="Refill", buttons=("Yes!",), icon="mug", accent=BLUE), 1.6, {}),
    (dict(title="Love it", buttons=("Yes!",), icon="heart", icon_colour=PINK, accent=PINK,
          pause_s=0.4), 1.6, {}),
    (dict(title="Dec 21", buttons=("OK",), icon="calendar", accent=BLUE), 1.6, {}),
    (dict(title="Setup", buttons=("Done",), icon="settings", accent=BLUE), 1.6, {}),
]


def main():
    os.makedirs(OUT, exist_ok=True)
    mask = os.path.join(OUT, ".led-mask.png")
    led_mask(mask)
    try:
        for folder, font in FONTS:
            os.makedirs(os.path.join(OUT, folder), exist_ok=True)
            for name, scenes in (("erase", [ERASE]), ("marquee", [DELETE]), ("buttons", [REFILL]),
                                 ("no-icon", [NOICON]), ("icons", ICONS),
                                 ("tour", [ERASE, REFILL] + ICONS + [DELETE])):
                render(name, scenes, mask, folder, font)
    finally:
        os.remove(mask)


if __name__ == "__main__":
    main()
