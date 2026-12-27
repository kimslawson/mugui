#!/usr/bin/env python3
"""Film mugui at work with mugreel: previews/*.gif.

    python3 -B make_reels.py                    all of them (from the mugui folder; needs mugreel)
    python3 -B make_reels.py datepicker ...     just these: lamp, datepicker, questions, settings

lamp films examples/lamp; the others film the small apps written out below. Each
run copies the current package (and mugtext.py) into the app, so the GIFs show
mugui as it is now.
"""
import os
import shutil
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
def _mugreel_path():
    """mugreel beside this repository (the public mugui repo) or in the working repo
    (shared/mugui's grandparent); else an installed one (pip install mugreel's folder)."""
    repo = HERE
    for base in (os.path.dirname(os.path.dirname(repo)), os.path.dirname(repo)):
        path = os.path.join(base, "mugreel")
        if os.path.isfile(os.path.join(path, "mugreel", "__init__.py")):
            return path
    return None


if _mugreel_path():
    sys.path.insert(0, _mugreel_path())
try:
    from mugreel import Reel  # noqa: E402
except ImportError:
    sys.exit("mugreel is needed: clone https://github.com/kimslawson/mugreel beside this "
             "repository, or pip install it")


def with_mugui(tmp):
    """Puts the current mugui package and mugtext.py into tmp/mpy."""
    shutil.rmtree(os.path.join(tmp, "mpy", "mugui"), ignore_errors=True)    # the current one, synced or not
    shutil.copytree(os.path.join(HERE, "mugui"), os.path.join(tmp, "mpy", "mugui"))
    shutil.copy2(os.path.join(HERE, "mugtext.py"), os.path.join(tmp, "mpy", "mugtext.py"))
    return tmp


def example(name):
    """A copy of examples/<name> with mugui in it."""
    tmp = tempfile.mkdtemp()
    shutil.copytree(os.path.join(HERE, "examples", name, "mpy"), os.path.join(tmp, "mpy"))
    return with_mugui(tmp)


def app(code):
    """A Studio project whose mpy/__main__.py is code, with mugui in it."""
    tmp = tempfile.mkdtemp()
    os.makedirs(os.path.join(tmp, "mpy"))
    with open(os.path.join(tmp, "mpy", "__main__.py"), "w") as fh:
        fh.write(code)
    with open(os.path.join(tmp, "mpy", "mps.json"), "w") as fh:
        fh.write('{"name": "demo", "version": "1.0.0", "dependencies": []}\n')
    return with_mugui(tmp)


def lamp():
    mug = Reel(example("lamp"))
    step = lambda d: (mug.tilt(**{d: 20}, seconds=0.3), mug.wait(0.4))  # noqa: E731
    mug.caption("mugui.Input: tilt for another colour")
    mug.wait(1)
    step("right")
    step("right")
    mug.wait(0.4)
    mug.caption("Tap: dim, bright")
    mug.tap()
    mug.wait(1)
    mug.tap()
    mug.wait(0.8)
    mug.caption("Shake: party mode")
    mug.shake(0.6)
    mug.wait(2)
    mug.shake(0.6)
    mug.caption("mugui.SettingsMenu: double tap")
    mug.wait(0.6)
    mug.tap(2)
    mug.wait(1.4)
    mug.caption("Tap a setting with a list...")
    mug.tap()
    mug.wait(1)
    mug.caption("...tilt to a value, tap to set it")
    step("left")
    step("left")
    mug.tap()
    mug.wait(1.2)
    step("right")
    mug.caption("A toggle flips where it is")
    mug.wait(0.4)
    step("right")
    mug.tap()
    mug.wait(1.2)
    mug.tap()
    mug.wait(0.8)
    mug.caption("Done: saved, even over redeploys")
    step("right")
    step("right")
    mug.tap()
    mug.wait(2)
    mug.save(os.path.join(HERE, "previews", "input-and-settings.gif"))


# A date on the screen; a double tap picks another with mugui.DatePicker.
DATE_APP = """
import micropyxel as pyxel
import mugui

pyxel.init(start_audio=False)
pyxel.set_palette([0x000000, 0xFFFFFF, 0x8A93A6, 0x7FD4FF], 0)
inp = mugui.Input()
font = mugui.default_font()
today = shown = (2026, 12, 21)

def show(date):
    y, m, d = date
    top, bottom = "%s %d" % (mugui.MONTHS[m - 1], d), str(y)
    pyxel.cls(0)
    font.text(16 - font.width(top) // 2, 2, top, 1)
    font.text(16 - font.width(bottom) // 2, 9, bottom, 2)
    pyxel.render_graphics()

while True:
    inp.frame()
    if "double" in inp.events:
        result = mugui.run(mugui.DatePicker(today, shown=shown, order="MDY"), inp)
        if result[0] == "ok":
            shown = result[1]
    show(shown)
"""

# Something moving on the screen, and mugui.Remote listening for questions.
QUESTIONS_APP = """
import math
import micropyxel as pyxel
import mugui

pyxel.init(start_audio=False)
COLOURS = (0xFF4D6D, 0xFFB02E, 0x3DDC84, 0x4FB7FF, 0xB57BFF)
pyxel.set_palette([0x000000] + list(COLOURS), 0)
remote = mugui.Remote.install()
inp = mugui.Input()
t = 0.0
while True:
    t += inp.frame()
    pyxel.cls(0)
    for x in range(32):
        y = 7.5 + 5.5 * math.sin(t * 2.2 + x * 0.35)
        pyxel.pset(x, int(y), 1 + (x // 7 + int(t * 2)) % 5)
    pyxel.render_graphics()
"""


# An app with three settings, shown on its screen; a double tap edits them with
# mugui.SettingsMenu (the README's example).
SETTINGS_APP = """
import micropyxel as pyxel
import mugui

pyxel.init(start_audio=False)
pyxel.set_palette([0x000000, 0xFFFFFF, 0x8A93A6, 0x7FD4FF, 0xFF5A4D, 0x1C2A33], 0)
s = mugui.Settings("labyrinth", fiendish=False, shaded=True, speed=3)
inp = mugui.Input()
font = mugui.default_font()

def show():
    mode = "Fiendish" if s["fiendish"] else "Classic"
    pyxel.cls(0)
    font.text(16 - font.width(mode) // 2, 1, mode, 4 if s["fiendish"] else 3)
    for k in range(5):                       # speed: 5 pips, as many lit
        lit = k < s["speed"]
        for y in range(10, 14):
            for x in range(3 + 6 * k, 7 + 6 * k):
                shade = (x + y) % 2 if s["shaded"] else 0
                pyxel.pset(x, y, (1 if shade else 3) if lit else 5)
    pyxel.render_graphics()

while True:
    inp.frame()
    if "double" in inp.events:
        mugui.SettingsMenu(s, [
            mugui.Action("New maze", "new"),
            mugui.Toggle("Mode", "fiendish", "Classic", "Fiendish"),
            mugui.Toggle("Look", "shaded", "Flat", "Shaded"),
            mugui.Choice("Speed", "speed", (1, 2, 3, 4, 5), ["Speed %d" % v for v in range(1, 6)]),
        ], title="Labyrinth").run(inp)
    show()
"""


def step(mug, d, n=1):
    for _ in range(n):
        mug.tilt(**{d: 20}, seconds=0.3)
        mug.wait(0.4)


def datepicker():
    mug = Reel(app(DATE_APP), start="2026-12-21T16:00Z")
    mug.caption("An app shows a date")
    mug.wait(1.6)
    mug.caption("Double tap: mugui.DatePicker")
    mug.tap(2)
    mug.wait(2.2)
    mug.caption("Tap the month for a sliding list")
    mug.tap()
    mug.wait(1.2)
    mug.caption("Tilt to a month, tap to set it")
    step(mug, "left", 2)
    mug.wait(0.4)
    mug.tap()
    mug.wait(1.2)
    mug.caption("Then the day")
    step(mug, "right")
    mug.tap()
    mug.wait(1)
    step(mug, "right", 3)
    mug.tap()
    mug.wait(1.2)
    mug.caption("OK is lit now the date has changed")
    step(mug, "right", 2)
    mug.wait(0.6)
    mug.tap()
    mug.caption("The app shows the date picked")
    mug.wait(2.4)
    mug.save(os.path.join(HERE, "previews", "date-picker.gif"))


def questions():
    mug = Reel(app(QUESTIONS_APP))
    mug.caption("An app runs, with mugui.Remote installed")
    mug.wait(1.8)
    mug.caption("A question arrives from a phone, through the Bot")
    mug.message('{"ask": {"id": "a7", "text": "Coffee?", "buttons": ["No", "Yes"], '
                '"icon": "question", "accent": "FFB000"}}')
    mug.wait(2)
    mug.caption("It shows over the app, which waits: tilt, tap")
    step(mug, "right")
    mug.wait(0.6)
    mug.tap()
    mug.wait(0.5)
    sent = [e.split(": ", 1)[1] for e in mug.events if e.startswith("mpyVmEvent")]
    mug.caption("The Bot gets " + (sent[-1] if sent else "(nothing)"))
    mug.wait(2.6)
    mug.caption("And the app carries on where it was")
    mug.wait(1.6)
    mug.save(os.path.join(HERE, "previews", "questions.gif"))


def settings():
    mug = Reel(app(SETTINGS_APP))
    mug.caption("An app shows its settings: a mode and a speed")
    mug.wait(1.8)
    mug.caption("Double tap: mugui.SettingsMenu")
    mug.tap(2)
    mug.wait(1.8)
    mug.caption("The title shows the focused setting's value")
    step(mug, "right")
    mug.wait(1)
    mug.caption("A toggle flips where it is")
    mug.tap()
    mug.wait(1.4)
    mug.caption("A longer choice opens a sliding list")
    step(mug, "right", 2)
    mug.wait(0.6)
    mug.tap()
    mug.wait(1.2)
    mug.caption("Tilt to a value, tap to set it")
    step(mug, "right", 2)
    mug.wait(0.4)
    mug.tap()
    mug.wait(1.2)
    mug.caption("Done: saved in NVS, even over redeploys")
    step(mug, "right")
    mug.wait(0.6)
    mug.tap()
    mug.wait(2.4)
    mug.save(os.path.join(HERE, "previews", "settings.gif"))


REELS = {"lamp": lamp, "datepicker": datepicker, "questions": questions, "settings": settings}

if __name__ == "__main__":
    for name in sys.argv[1:] or REELS:
        if name not in REELS:
            sys.exit("no reel %r (they are %s)" % (name, ", ".join(REELS)))
        REELS[name]()
