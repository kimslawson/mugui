"""mugui's input and settings, run on mugreel's simulated mug.

    python3 -m unittest discover -s tests       (from the mugui folder; needs mugreel)
"""
import contextlib
import io
import json
import os
import shutil
import sys
import tempfile
import textwrap
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
MUGUI = os.path.join(os.path.dirname(HERE), "mugui")
def _mugreel_path():
    """mugreel beside this repository (the public mugui repo) or in the working repo
    (shared/mugui's grandparent); else an installed one (pip install mugreel's folder)."""
    repo = os.path.dirname(HERE)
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

LOOP = """
import time
import micropyxel as pyxel
import mugui
pyxel.init()
inp = mugui.Input({args})
log = []
while True:
    inp.frame()
    for e in inp.events:
        log.append((time.ticks_ms(), e))
"""


class Base(unittest.TestCase):
    def app(self, source, nvs=None):
        folder = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, folder)
        shutil.copytree(MUGUI, os.path.join(folder, "mugui"))
        with open(os.path.join(folder, "__main__.py"), "w") as fh:
            fh.write(textwrap.dedent(source))
        mug = Reel(folder)
        for ns, values in (nvs or {}).items():
            mug.nvs(ns, **values)
        self.addCleanup(mug.close)
        return mug

    def events(self, mug, since=0):
        return [e for t, e in mug.find("log") if t >= since]


class Taps(Base):
    def test_tap_and_double(self):
        mug = self.app(LOOP.format(args=""))
        mug.wait(0.2)
        mug.tap()
        mug.wait(0.6)
        mug.tap(2)
        mug.wait(0.6)
        self.assertEqual(self.events(mug), ["tap", "double"])

    def test_triple(self):
        mug = self.app(LOOP.format(args="triple=True"))
        mug.wait(0.2)
        mug.tap(3)
        mug.wait(1.2)
        mug.tap(2)
        mug.wait(0.3)
        self.assertEqual(self.events(mug), ["triple"])        # the double is still waiting...
        mug.wait(0.6)
        self.assertEqual(self.events(mug), ["triple", "double"])   # ...for a third tap that never came

    def test_held(self):
        mug = self.app(LOOP.format(args="") + "    held = inp.held_s\n")
        mug.wait(0.2)
        mug.hold(0.6)
        self.assertAlmostEqual(mug.find("held"), 0.6, delta=0.1)


class Tilt(Base):
    def test_steps_and_repeats(self):
        mug = self.app(LOOP.format(args=""))
        mug.wait(0.2)
        mug.tilt(left=10, seconds=1)                           # under tilt_deg: nothing
        mug.wait(0.5)
        self.assertEqual(self.events(mug), [])
        mug.tilt(left=20, seconds=1.35)                        # at once, then at 0.6, 0.9 and 1.2 s
        mug.wait(0.5)
        mug.tilt(toward=20, seconds=0.3)
        mug.wait(0.5)
        self.assertEqual(self.events(mug), ["left"] * 4 + ["toward"])

    def test_wobbles_dont_retrigger(self):
        mug = self.app(LOOP.format(args=""))
        mug.wait(0.2)
        mug.tilt(right=14)
        mug.wait(0.3)
        for deg in (9, 13, 9, 14):                             # dips under 12 but over 60 % of it
            mug.tilt(right=deg)
            mug.wait(0.1)
        self.assertEqual(self.events(mug), ["right"])

    def test_downhill(self):
        mug = self.app(LOOP.format(args="") + "    d = inp.downhill\n")
        mug.tilt(right=20, toward=20)
        mug.wait(1)
        x, y = mug.find("d")
        self.assertAlmostEqual(x, 0.342, delta=0.01)          # sin 20 degrees
        self.assertAlmostEqual(y, 0.342, delta=0.01)
        self.assertEqual(round(mug.find("inp").pitch), -20)

    def test_shake(self):
        mug = self.app(LOOP.format(args=""))
        mug.wait(0.2)
        mug.shake(0.9)
        mug.wait(0.5)
        self.assertEqual([e for e in self.events(mug) if e == "shake"], ["shake"])
        mug.shake(3)                                           # keep shaking: another after each rest
        self.assertEqual([e for e in self.events(mug) if e == "shake"], ["shake"] * 4)   # 1 + 3

    def spins(self, mug):
        return [e for e in self.events(mug) if e == "spin"]

    def test_spin(self):
        mug = self.app(LOOP.format(args=""))
        mug.wait(0.2)
        mug.turn(360, 2)                                       # one smooth turn in 2 s
        mug.wait(0.5)
        self.assertEqual(self.spins(mug), ["spin"])
        mug.turn(-360, 1.5)                                    # the other way counts too
        mug.wait(0.5)
        self.assertEqual(self.spins(mug), ["spin"] * 2)
        self.assertEqual(self.events(mug).count("left") + self.events(mug).count("shake"), 0)

    def test_slow_or_jerky_turns_dont_spin(self):
        mug = self.app(LOOP.format(args=""))
        mug.wait(0.2)
        mug.turn(360, 4.5)                                     # too slow
        mug.wait(3.5)                                          # (or it adds to the next turn)
        mug.turn(300, 1.2)                                     # back and forth: 360 net, 480 in all
        mug.turn(-60, 0.4)
        mug.turn(120, 0.6)
        mug.wait(3.5)
        mug.turn(300, 1)                                       # not far enough
        mug.wait(3.5)
        mug.tilt(left=60)                                      # tipped over: yaw isn't trusted
        mug.wait(0.5)
        mug.turn(360, 2)
        self.assertEqual(self.spins(mug), [])


class SettingsStore(Base):
    def test_defaults_saved_and_types(self):
        mug = self.app("""
            import time, mugui
            s = mugui.Settings("t", on=True, n=3, x=1.5, name="ab")
            first = (s["on"], s["n"], s["x"], s["name"])
            s["on"], s["n"], s["x"], s["name"] = False, 7, 2.25, "mug"
            again = mugui.Settings("t", on=True, n=3, x=1.5, name="ab")
            second = (again["on"], again["n"], again["x"], again["name"])
            while True: time.sleep(1)
        """, nvs={"t": {"n": 5}})
        mug.wait(0.1)
        self.assertEqual(mug.find("first"), (True, 5, 1.5, "ab"))
        self.assertEqual(mug.find("second"), (False, 7, 2.25, "mug"))

    def test_bad_keys(self):
        mug = self.app("""
            import time, mugui
            try:
                mugui.Settings("t", a_key_far_too_long=1)
            except ValueError:
                long_key = True
            s = mugui.Settings("t", a=1)
            try:
                s["b"] = 2
            except KeyError:
                unknown = True
            while True: time.sleep(1)
        """)
        mug.wait(0.1)
        self.assertTrue(mug.find("long_key") and mug.find("unknown"))


class Menu(Base):
    MENU = """
        import micropyxel as pyxel, mugui
        pyxel.init()
        s = mugui.Settings("t", fiendish=False, speed=3)
        inp = mugui.Input()
        menu = mugui.SettingsMenu(s, [mugui.Action("New", "new"),
                                      mugui.Toggle("Mode", "fiendish", "Classic", "Fiendish"),
                                      mugui.Choice("Speed", "speed", (1, 2, 3, 4, 5))])
        result = menu.run(inp)
        changed = sorted(menu.changed)
        import time
        while True: time.sleep(1)
    """

    def step(self, mug, right=1):
        for _ in range(abs(right)):
            mug.tilt(**{"right" if right > 0 else "left": 20}, seconds=0.25)
            mug.wait(0.3)

    def test_toggle_choose_done(self):
        mug = self.app(self.MENU)
        mug.wait(0.3)
        self.assertEqual(mug.find("menu").dialog.title, "Settings")       # on New
        self.step(mug)
        self.assertEqual(mug.find("menu").dialog.title, "Classic")
        mug.tap()
        mug.wait(0.5)
        self.assertEqual(mug.find("menu").dialog.title, "Fiendish")
        self.step(mug)
        mug.tap()                                                         # Speed: opens its list on 3
        mug.wait(0.5)
        self.assertEqual(mug.find("menu").dialog.buttons[mug.find("menu").dialog.focus], "3")
        self.step(mug, 2)
        mug.tap()                                                         # 5: back, focus on Speed
        mug.wait(0.5)
        self.assertEqual(mug.find("menu").dialog.title, "5")
        self.step(mug)
        mug.tap()                                                         # Done
        mug.wait(0.5)
        self.assertEqual((mug.find("result"), mug.find("changed")), ("done", ["fiendish", "speed"]))
        self.assertEqual((mug.find("s")["fiendish"], mug.find("s")["speed"]), (True, 5))

    def test_action(self):
        mug = self.app(self.MENU)
        mug.wait(0.3)
        mug.tap()
        mug.wait(0.5)
        self.assertEqual((mug.find("result"), mug.find("changed")), ("new", []))


class Dialogs(Base):
    def test_run_and_ask(self):
        mug = self.app("""
            import micropyxel as pyxel, mugui, time
            pyxel.init()
            inp = mugui.Input()
            first = mugui.Dialog("Erase?", ("No", "Yes")).run(inp)
            second = mugui.ask("Sure?", ("No", "Yes"), inp=inp)
            while True: time.sleep(1)
        """)
        mug.wait(0.3)
        mug.tilt(right=20, seconds=0.3)
        mug.tap()
        mug.wait(0.5)
        mug.tap()
        mug.wait(0.5)
        self.assertEqual((mug.find("first"), mug.find("second")), (1, 0))


class Remote(Base):
    APP = """
        import micropyxel as pyxel, mugui
        pyxel.init()
        remote = mugui.Remote.install()
        inp = mugui.Input()
        pyxel.rect(3, 3, 5, 5, 8)                 # something of the app's own on the screen
        pyxel.render_graphics()
        frames = 0
        while True:
            inp.frame()
            frames += 1
    """

    def test_parse(self):
        mug = self.app(self.APP)
        mug.wait(0.1)
        parse = mug.find("mugui").remote.parse
        kind, a = parse('{"ask": {"id": "a1", "text": "  Tea   now? ", "buttons": ["No", "", "Yes"], '
                        '"icon": "nope", "accent": "#00ff00", "default": 9}}')
        self.assertEqual((kind, a["text"], a["buttons"], a["icon"], a["accent"], a["default"]),
                         ("ask", "Tea now?", ["No", "Yes"], None, 0x00FF00, 1))
        self.assertEqual(parse('{"cancel": "a1"}'), ("cancel", "a1"))
        kind, a = parse("/ask Lunch? | Now | Later")
        self.assertEqual((a["text"], a["buttons"], a["icon"]), ("Lunch?", ["Now", "Later"], "question"))
        self.assertEqual(parse('{"run": "flags"}'), None)
        self.assertEqual(parse("flags"), None)
        many = json.dumps({"ask": {"text": "x", "buttons": ["b"] * 20}})
        self.assertEqual(len(parse(many)[1]["buttons"]), 8)

    def test_answer_cancel_and_screen(self):
        mug = self.app(self.APP)
        mug.wait(0.3)
        before = bytes(mug._session.frame)
        mug.message('{"ask": {"id": "a1", "text": "Coffee?", "buttons": ["No", "Yes"], "default": 1}}')
        mug.wait(0.5)
        frames = mug.find("frames")
        self.assertNotEqual(bytes(mug._session.frame), before)    # the dialog is up...
        mug.wait(0.5)
        self.assertEqual(mug.find("frames"), frames)               # ...and the app waits
        mug.tap()
        mug.wait(0.6)
        self.assertEqual(bytes(mug._session.frame), before)        # its screen is back
        self.assertGreater(mug.find("frames"), frames)             # and it carries on
        self.assertEqual(mug.events[-1][-27:], '{"id":"a1","b":1,"t":"Yes"}')
        mug.message('{"ask": {"id": "a2", "text": "Tea?"}}')
        mug.message('{"ask": {"id": "a3", "text": "Cake?"}}')
        mug.wait(0.3)
        mug.message('{"cancel": "a3"}')                            # still waiting: just dropped
        mug.message('{"cancel": "a2"}')                            # showing: taken down
        mug.wait(0.5)
        self.assertEqual([e[-17:] for e in mug.events[-2:]], ['{"id":"a3","b":-1}'[-17:], '{"id":"a2","b":-1}'[-17:]])
        self.assertEqual(bytes(mug._session.frame), before)

    def test_reply_fits(self):
        mug = self.app(self.APP)
        mug.wait(0.1)
        text = mug.find("mugui").remote.reply("x" * 24, 3, "A rather long button label")
        self.assertLessEqual(len(text.encode()), 63)
        self.assertEqual(text, '{"id":"%s","b":3}' % ("x" * 24))


if __name__ == "__main__":
    with contextlib.redirect_stdout(io.StringIO()):
        unittest.main()
