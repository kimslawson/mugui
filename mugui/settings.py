# mugui.settings: an app's settings, kept across redeploys, and a menu for them.
#
#   s = mugui.Settings("labyrinth", fiendish=False, shaded=True, speed=3)
#   s["shaded"]                   # the value: the saved one, else the default
#   s["shaded"] = False           # saved at once
#
#   menu = mugui.SettingsMenu(s, [
#       mugui.Action("New maze", "new"),
#       mugui.Toggle("Mode", "fiendish", "Classic", "Fiendish"),
#       mugui.Toggle("Look", "shaded", "Flat", "Shaded"),
#       mugui.Choice("Speed", "speed", (1, 2, 3, 4, 5)),
#   ], accent=0x7FD4FF, font=sans)
#   result = menu.run(inp)        # "done", or an Action's result; menu.changed: keys
#
# or drive it yourself like a Dialog: menu.update(dt, pitch); menu.draw();
# on a tap, result = menu.tap() (None while it stays open).
#
# The menu: the settings' names as buttons, and [Done]; the title shows the
# focused one's value (on [Look]: "Shaded"), or the menu's title. Tapping a Toggle (or any Choice of two)
# flips it on the spot; tapping a longer Choice opens its values as a sliding
# list, starting at the current one. Every change is saved at once.
#
# Values are bools, ints, floats or short strings. Keys (and the namespace) are
# at most 15 characters: the ESP32's NVS rule. Where there's no NVS (plain
# desktop Python) they go to a file, settings-<namespace>.json.
#
# Part of the mugui package; canonical copy shared/mugui/mugui/.

import json

from .dialog import Dialog, run


class Settings:
    def __init__(self, namespace, **defaults):
        if not 0 < len(namespace) <= 15:
            raise ValueError("mugui: a settings namespace is 1-15 characters")
        for k, v in defaults.items():
            if len(k) > 15:
                raise ValueError("mugui: setting %r: keys are at most 15 characters" % k)
            if not isinstance(v, (bool, int, float, str)):
                raise ValueError("mugui: setting %r: values are bools, ints, floats or strings" % k)
        self.namespace, self.defaults = namespace, defaults
        self.values = dict(defaults)
        self.nvs = None
        try:
            import esp32
            self.nvs = esp32.NVS(namespace)
        except Exception:
            pass
        self._load()

    def __getitem__(self, key):
        return self.values[key]

    def __setitem__(self, key, value):
        if key not in self.defaults:
            raise KeyError("mugui: no setting %r (give it a default in Settings())" % key)
        self.values[key] = type(self.defaults[key])(value)
        self._save(key)

    def __contains__(self, key):
        return key in self.values

    def get(self, key, default=None):
        return self.values.get(key, default)

    def reset(self):
        """Back to the defaults, saved."""
        for key, value in self.defaults.items():
            self.values[key] = value
            self._save(key)

    def _load(self):
        if self.nvs is None:
            try:
                with open(self._file()) as fh:
                    saved = json.load(fh)
            except (OSError, ValueError):
                return
            for key, value in saved.items():
                if key in self.defaults:
                    self.values[key] = type(self.defaults[key])(value)
            return
        for key, default in self.defaults.items():
            try:
                if isinstance(default, (bool, int)):
                    self.values[key] = type(default)(self.nvs.get_i32(key))
                else:
                    buf = bytearray(256)
                    n = self.nvs.get_blob(key, buf)
                    text = bytes(buf[:n]).decode()
                    self.values[key] = float(text) if isinstance(default, float) else text
            except (OSError, ValueError):
                pass                                    # not saved yet: the default

    def _save(self, key):
        value = self.values[key]
        try:
            if self.nvs is None:
                with open(self._file(), "w") as fh:
                    json.dump(self.values, fh)
                return
            if isinstance(value, (bool, int)):
                self.nvs.set_i32(key, int(value))
            else:
                self.nvs.set_blob(key, (repr(value) if isinstance(value, float) else value).encode())
            self.nvs.commit()
        except Exception as error:
            print("mugui: couldn't save setting %s (%s)" % (key, error))

    def _file(self):
        return "settings-%s.json" % self.namespace


class Choice:
    """A setting with these values; texts: how each shows (default: str(value))."""

    def __init__(self, label, key, values, texts=None):
        self.label, self.key, self.values = label, key, tuple(values)
        self.texts = tuple(texts) if texts else tuple(str(v) for v in self.values)

    def text(self, value):
        return self.texts[self.values.index(value)] if value in self.values else str(value)


class Toggle(Choice):
    """A setting that's on or off (True or False), shown as off / on."""

    def __init__(self, label, key, off="Off", on="On"):
        Choice.__init__(self, label, key, (False, True), (off, on))


class Action:
    """A button that closes the menu: run() and tap() return `result` (default: the label)."""

    def __init__(self, label, result=None):
        self.label, self.result = label, label if result is None else result


ICON = ("..#.#..", ".#####.", "###.###", ".#...#.", "###.###", ".#####.", "..#.#..")   # a cog


class SettingsMenu:
    def __init__(self, settings, items, title="Settings", done="Done", icon=ICON, **kw):
        """Other keyword arguments go to each Dialog (accent, font, palette_base, ...)."""
        self.settings, self.items = settings, list(items)
        self.title, self.done, self.icon = title, done, icon
        self.kw = kw
        self.kw.setdefault("accent", 0x2D7DFF)
        self.kw.setdefault("pause_s", 1.5)
        self.changed = set()
        self.item = None                       # the Choice whose list is open
        self._main(0)

    def _title(self, n):
        it = self.items[n] if n < len(self.items) else None
        if isinstance(it, Choice):
            return it.text(self.settings[it.key])      # the button says what it's the value of
        return self.title

    def _main(self, focus):
        self.item = None
        self.dialog = Dialog(self._title(focus), [it.label for it in self.items] + [self.done],
                             icon=self.icon, default=focus, **self.kw)

    def update(self, dt, pitch=None):
        self.dialog.update(dt, pitch)
        if self.item is None:
            self.dialog.set_title(self._title(self.dialog.focus))

    def draw(self, clear=True):
        self.dialog.draw(clear)

    def step(self, d):
        self.dialog.step(d)

    def tap(self):
        """None while the menu stays open; then "done", or an Action's result."""
        n = self.dialog.tap()
        if self.item is not None:              # a value list: take it, go back
            it = self.item
            self._set(it, it.values[n])
            self._main(self.items.index(it))
            return None
        if n == len(self.items):
            return "done"
        it = self.items[n]
        if isinstance(it, Action):
            return it.result
        now = self.settings[it.key]
        if len(it.values) <= 2:                # flip it on the spot
            i = it.values.index(now) if now in it.values else -1
            self._set(it, it.values[(i + 1) % len(it.values)])
            self.dialog.set_title(self._title(n))
            return None
        kw = dict(self.kw)
        kw.setdefault("repeat_fast_s", 0.12)
        kw.setdefault("pan_px_s", 200.0)
        self.item = it
        self.dialog = Dialog(it.label, it.texts, icon=self.icon, center=True,
                             default=it.values.index(now) if now in it.values else 0, **kw)
        return None

    def _set(self, it, value):
        if self.settings[it.key] != value:
            self.settings[it.key] = value
            self.changed.add(it.key)

    def run(self, inp):
        """Shows the menu until it closes; returns what tap() did ("done" or an
        Action's result). inp: a mugui.Input."""
        return run(self, inp)
