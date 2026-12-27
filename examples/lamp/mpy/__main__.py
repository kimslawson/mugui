# A desk lamp: mugui's Input and Settings in one small app.
#
#   Tilt left/right   another colour (hold the tilt to keep going)
#   Shake             party mode on or off
#   Tap               dim / bright
#   Double tap        settings: colour, brightness, party mode, and Reset
#
# Everything is remembered across redeploys (NVS).
import micropyxel as pyxel

import mugui

COLOURS = (("Warm", 0xFFB060), ("Cool", 0xC8E0FF), ("Rose", 0xFF6080), ("Mint", 0x60FFB0),
           ("Sky", 0x50A0FF))
NAMES = tuple(name for name, _ in COLOURS)

pyxel.init()
inp = mugui.Input(repeat_first_s=0.5, repeat_s=0.4)
s = mugui.Settings("lamp", colour="Warm", brightness=100, party=False)
menu_items = [
    mugui.Choice("Colour", "colour", NAMES),
    mugui.Choice("Bright", "brightness", (25, 50, 75, 100), ("25%", "50%", "75%", "100%")),
    mugui.Toggle("Party", "party"),
    mugui.Action("Reset", "reset"),
]


def shade(rgb, level):
    return sum(int((rgb >> k & 255) * level / 100) << k for k in (16, 8, 0))


t = 0.0
try:
    while True:
        t += inp.frame()
        for e in inp.events:
            i = NAMES.index(s["colour"])
            if e in ("left", "right"):
                s["colour"] = NAMES[(i + (1 if e == "right" else -1)) % len(NAMES)]
            elif e == "shake":
                s["party"] = not s["party"]
            elif e == "tap":
                s["brightness"] = 25 if s["brightness"] > 25 else 100
            elif e == "double":
                if mugui.SettingsMenu(s, menu_items, title="Lamp", accent=0xFFB060).run(inp) == "reset":
                    s.reset()
        colour = COLOURS[int(t * 4) % len(COLOURS)][1] if s["party"] else dict(COLOURS)[s["colour"]]
        pyxel.set_palette([0, shade(colour, s["brightness"]), shade(colour, s["brightness"] // 3)], 0)
        pyxel.cls(0)
        pyxel.circ(15.5, 7.5, 6, 2)          # glow
        pyxel.circ(15.5, 7.5, 4, 1)          # bulb
        pyxel.render_graphics()
finally:
    inp.close()
    pyxel.destroy()
