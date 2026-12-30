# mugui.dialog: retro dialogs for the PixelMug's 32 x 16 display.
#
#   icon (7x7)  Title, marquee if long      rows 0-7
#   [ No ] [ Yes ] ...                      rows 9-15: all 32 px, pans if long
#
# Black background, white content, one accent colour for the focused button.
# Buttons are filled, with the label knocked out in black and 1-px rounded
# corners. A title wider than its column scrolls as a marquee: it starts
# pinned, waits pause_s, scrolls smoothly until its end shows, waits, then jumps
# back and repeats. The marquee window starts 1 px left of the text, so a
# letter scrolling out shows as a sliver: a hint that it moves. Buttons that
# don't fit hang off the right edge; the row pans to keep the focused one (and
# a peek of its neighbour) in view.
#
# Input (the app forwards it): tilt left/right steps the focus (holding a tilt
# repeats), a tap chooses. Disabled buttons are drawn grey and skipped.
#
# Limits: a title shows 6 characters before it scrolls (8 without an icon);
# a button label shows in full up to 7 characters (a
# longer one is wider than the screen and clips). Icons are 7x7, one colour, from the
# Mug Moji font (see ICONS).
# font=: the text's font. Normally Mug Sans (proportional: fits more), loaded
# once through mugtext.py from the app's fonts/mug-sans.mugfont.json or the copy
# in this package; the built-in 4x6 font if mugtext.py isn't there. Any
# mugtext.Font works; font=mugui.BUILTIN asks for the built-in font.
#
#   d = mugui.Dialog("Erase?", ("No", "Yes"), icon="warning", accent=0xFF3B5C)
#   every frame:  d.update(dt, pitch)   # pitch in degrees, + = rim tipped left
#                 d.draw()              # draws the whole screen
#   on a tap:     choice = d.tap()      # index of the chosen button
#
# or blocking:    choice = d.run(inp)          # inp: a mugui.Input
#                 choice = mugui.ask("Erase?", ("No", "Yes"), inp=inp)
#
# DatePicker: "Pick a date" over [Year] [Month] [Day] [OK] [Today] [Cancel]; choosing
# a field opens a sliding list of its values. Same update/draw/tap, and tap()
# returns None while it stays open, then ("ok", (y, m, d)) or ("cancel", None).
#
#   p = mugui.DatePicker((2026, 12, 13), order="MDY")
#
# Part of the mugui package (import mugui; mugui.Dialog). Canonical copy:
# shared/mugui/mugui/. Apps carry copies (MicroPython imports from the app's own
# folder); shared/mugui/sync.py updates them.

import math

import micropyxel as pyxel

W, H = 32, 16
ADVANCE = 4             # built-in font: every character is 4 px wide (3 + gap)
BUTTON_Y, BUTTON_H = 9, 7
GAP = 1                 # between buttons
PEEK = 4                # px of the next button kept in view when panning

# Standard icons, by name: characters of the Mug Moji font (shared/fonts), whose
# one-colour 7x7 shapes are the icons: white shapes, symbols knocked out (ok is a
# bold check: knocked out of a circle it looked too much like error's X). Mug Moji 5
# has 5x5 versions of the same characters: icon_rows(icon, size=5), for small spots
# in an app's own drawing. Any other Mug Moji character works as an icon too
# (icon="\u2605" for the star), and so do 7 rows of "#" and ".".
ICONS = {
    "warning": "\u26a0",       # ⚠
    "info": "\u2139",          # ℹ
    "question": "\u2753",      # ❓
    "error": "\u2297",         # ⊗
    "ok": "\u2713",            # ✓
    "mug": "\ue000",           # no Unicode character: Mug Moji keeps it in the Private Use Area
    "heart": "\u2764",         # ❤
    "calendar": "\U0001f4c5",  # 📅
    "settings": "\u2699",      # ⚙ (SettingsMenu's)
}
MOJI_FONTS = {7: "mug-moji.mugfont.json", 5: "mug-moji5.mugfont.json"}   # icon size -> font
_MOJI = {}                      # size -> the font's glyph table, loaded once
_ROWS = {}                      # (character, size) -> its rows, as made


def _moji(size):
    """Mug Moji's glyphs at this size (7 or 5; the built font's "g" table): the app's
    own fonts/ copy if it has one, else the copy in this package; {} if neither can be
    read."""
    if size not in _MOJI:
        import json
        name = MOJI_FONTS[size]
        here = __file__.rsplit("/", 1)[0] if "/" in __file__ else "mugui"
        table = {}
        for path in ("fonts/" + name, here + "/" + name):
            try:
                with open(path) as fh:
                    table = json.load(fh)["g"]
                break
            except (OSError, ValueError, KeyError):
                pass
        if not table:
            print("mugui: no %s, so no %dx%d icons" % (name, size, size))
        _MOJI[size] = table
    return _MOJI[size]


def icon_rows(icon, size=7):
    """An icon as `size` rows of "#" and ".": from a name (ICONS), a Mug Moji
    character, or rows given as they are. size: 7 (Mug Moji, the dialogs' icons) or 5
    (Mug Moji 5). None for no icon, or one the font lacks."""
    if not icon:
        return None
    if not isinstance(icon, str):
        return icon                              # rows of its own
    ch = ICONS.get(icon, icon)
    rows = _ROWS.get((ch, size))
    if rows is None:
        g = _moji(size).get(ch)                  # [advance, x0, y0, width, row bits]
        if g is None:
            print("mugui: no %dx%d icon %r" % (size, size, icon))
            return None
        _, x0, y0, w, bits = g
        grid = [["."] * size for _ in range(size)]
        for ry, b in enumerate(bits):
            for rx in range(w):
                x, y = x0 + rx, y0 + ry
                if (b >> (w - 1 - rx)) & 1 and 0 <= x < size and 0 <= y < size:
                    grid[y][x] = "#"
        rows = _ROWS[(ch, size)] = tuple("".join(r) for r in grid)
    return rows


BUILTIN = False          # font=BUILTIN: the mug's own 4x6 font
_DEFAULT = []


def default_font():
    """Mug Sans (a mugtext.Font), loaded once; BUILTIN if it can't be."""
    if not _DEFAULT:
        font = BUILTIN
        try:
            import mugtext
            here = __file__.rsplit("/", 1)[0] if "/" in __file__ else "mugui"
            for path in ("fonts/mug-sans.mugfont.json", here + "/mug-sans.mugfont.json"):
                try:
                    font = mugtext.Font(path)
                    break
                except OSError:
                    pass
        except ImportError:
            pass
        _DEFAULT.append(font)
    return _DEFAULT[0]


MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")


def text_width(s):
    return len(s) * ADVANCE - 1 if s else 0


class Dialog:
    def __init__(self, title, buttons=("OK",), icon="warning", default=0,
                 accent=0xFF3B5C, white=0xFFFFFF, icon_colour=None,
                 pause_s=3.0, scroll_px_s=10.0, select_deg=10.0, repeat_s=0.45,
                 pan_px_s=60.0, palette_base=251, disabled=(), grey=0x4A4A4A,
                 center=False, repeat_fast_s=None, font=None):
        """disabled: indices of buttons shown grey and skipped by the focus.
        center: keep the focused button in the middle (a sliding list).
        repeat_fast_s: after a few repeats of a held tilt, repeat this fast.
        font: a mugtext.Font for the title and labels (default: Mug Sans; BUILTIN
        for the mug's own font)."""
        self.font = (default_font() if font is None else font) or None
        self.title = title
        self.buttons = tuple(buttons) or ("OK",)
        self.icon = icon_rows(icon)              # 7 rows of "#"/"." or None
        self.disabled = set(disabled)
        self.center, self.repeat_fast_s = center, repeat_fast_s
        self.focus = max(0, min(len(self.buttons) - 1, default))
        if self.focus in self.disabled:
            self.focus = next((i for i in range(len(self.buttons)) if i not in self.disabled), 0)
        self.result = None
        self.pause_s, self.scroll_px_s = pause_s, scroll_px_s
        self.select_deg, self.repeat_s, self.pan_px_s = select_deg, repeat_s, pan_px_s
        # Palette: white, accent, icon colour, grey at palette_base.. (pick a free spot).
        self.c_white, self.c_accent, self.c_icon = palette_base, palette_base + 1, palette_base + 2
        self.c_grey = palette_base + 3
        pyxel.set_palette([white, accent, icon_colour if icon_colour is not None else white, grey],
                          palette_base)
        # Title column: right of the icon, or the whole width without one.
        self.text_x = 9 if self.icon else 1
        self.view_x = self.text_x - 1            # marquee window starts 1 px left of the text
        self.view_w = W - self.view_x
        self.overflow = max(0, self.width(title) - (W - self.text_x))
        self.t = 0.0                             # marquee clock
        # Buttons: label width + 1 px padding each side, 1 px apart.
        self.widths = [self.width(b) + 2 for b in self.buttons]
        self.lefts = []
        x = 0
        for w in self.widths:
            self.lefts.append(x)
            x += w + GAP
        self.total = x - GAP
        self.fits = self.total <= W
        self.pan = 0.0
        self.pan_target = 0.0
        self._keep_focus_visible(jump=True)
        self.held = 0                            # current tilt direction
        self.hold_t = 0.0
        self.repeats = 0

    def set_title(self, title):
        """Change the title (the marquee restarts if it changed)."""
        if title != self.title:
            self.title, self.t = title, 0.0
            self.overflow = max(0, self.width(title) - (W - self.text_x))

    def width(self, s):
        return self.font.width(s) if self.font else text_width(s)

    def write(self, x, y, s, col):
        if self.font:
            self.font.text(x, y, s, col)
        else:
            pyxel.text(x, y, s, col)

    # ---- input ----

    def update(self, dt, pitch=None):
        """Advance animations; pitch (degrees, + = rim to the left) moves the focus."""
        self.t += dt
        if pitch is not None:
            d = -1 if pitch > self.select_deg else 1 if pitch < -self.select_deg else 0
            if d != self.held:
                self.held, self.hold_t, self.repeats = d, 0.0, 0
                if d:
                    self.step(d)
            elif d:
                self.hold_t += dt
                every = self.repeat_fast_s if self.repeat_fast_s and self.repeats >= 3 else self.repeat_s
                while self.hold_t >= every:
                    self.hold_t -= every
                    self.repeats += 1
                    self.step(d)
        if self.pan != self.pan_target:
            step = self.pan_px_s * dt
            if abs(self.pan_target - self.pan) <= step:
                self.pan = self.pan_target
            else:
                self.pan += step if self.pan_target > self.pan else -step

    def step(self, d):
        n = self.focus + d
        while 0 <= n < len(self.buttons) and n in self.disabled:
            n += d
        if 0 <= n < len(self.buttons):
            self.focus = n
        self._keep_focus_visible()

    def tap(self):
        """Choose the focused button; returns its index (never a disabled one)."""
        self.result = self.focus
        return self.result

    def run(self, inp):
        """Shows the dialog until a button is tapped; returns its index. inp: a mugui.Input."""
        return run(self, inp)

    def _keep_focus_visible(self, jump=False):
        if self.fits:
            self.pan_target = float(self.total - W)       # right-aligned (negative pan)
        elif self.center:
            mid = self.lefts[self.focus] + self.widths[self.focus] / 2.0
            self.pan_target = float(max(0, min(self.total - W, int(mid - W / 2.0))))
        else:
            left = self.lefts[self.focus]
            right = left + self.widths[self.focus]
            first, last = self.focus == 0, self.focus == len(self.buttons) - 1
            target = self.pan_target
            if right + (0 if last else PEEK) > target + W:
                target = right + (0 if last else PEEK) - W
            if left - (0 if first else PEEK) < target:
                target = left - (0 if first else PEEK)
            self.pan_target = float(max(0, min(self.total - W, target)))
        if jump:
            self.pan = self.pan_target

    # ---- marquee ----

    def title_offset(self):
        """How far the title is scrolled left, in whole pixels."""
        if not self.overflow:
            return 0
        scroll_s = self.overflow / self.scroll_px_s
        cycle = self.pause_s + scroll_s + self.pause_s
        t = self.t % cycle
        if t < self.pause_s:
            return 0
        if t < self.pause_s + scroll_s:
            return int((t - self.pause_s) * self.scroll_px_s)
        return self.overflow

    # ---- drawing ----

    def draw(self, clear=True):
        if clear:
            pyxel.cls(0)
        if self.icon:
            for y, row in enumerate(self.icon[:7]):
                for x, ch in enumerate(row[:7]):
                    if ch == "#":
                        pyxel.pset(x, y, self.c_icon)
        pyxel.clip(self.view_x, 0, self.view_w, BUTTON_Y - 1)
        self.write(self.text_x - self.title_offset(), 1, self.title, self.c_white)
        pyxel.clip()
        ox = -int(math.floor(self.pan + 0.5))   # floor: pan is negative when right-aligned
        for n, label in enumerate(self.buttons):
            x, w = ox + self.lefts[n], self.widths[n]
            if x + w <= 0 or x >= W:
                continue
            fill = self.c_accent if n == self.focus else self.c_grey if n in self.disabled else self.c_white
            pyxel.rect(x, BUTTON_Y, w, BUTTON_H, fill)
            for cx, cy in ((x, BUTTON_Y), (x + w - 1, BUTTON_Y),
                           (x, BUTTON_Y + BUTTON_H - 1), (x + w - 1, BUTTON_Y + BUTTON_H - 1)):
                pyxel.pset(cx, cy, 0)                     # rounded corners
            pyxel.clip(max(0, x), BUTTON_Y, max(0, min(W, x + w) - max(0, x)), BUTTON_H)
            self.write(x + 1, BUTTON_Y + 1, label, 0)     # knocked out
            pyxel.clip()


def run(widget, inp):
    """Shows a dialog, picker or settings menu until a tap gives a result (not
    None); returns it. inp: a mugui.Input. Taps waiting from before are dropped."""
    inp.clear()
    while True:
        dt = inp.frame()
        for e in inp.events:
            if e == "tap":
                result = widget.tap()
                if result is not None:
                    inp.clear()
                    return result
        widget.update(dt, inp.pitch)
        widget.draw()
        pyxel.render_graphics()


def ask(title, buttons=("OK",), read_pitch=None, frame_ms=40, inp=None, **kw):
    """Shows a dialog until a button is tapped; returns its index.
    inp: a mugui.Input (or, the older way, read_pitch: a function returning the
    pitch in degrees, or None)."""
    if inp is not None:
        return run(Dialog(title, buttons, **kw), inp)
    import time
    import mpy_button
    d = Dialog(title, buttons, **kw)
    mpy_button.clear()
    last = time.ticks_ms()
    while True:
        now = time.ticks_ms()
        dt = min(0.1, time.ticks_diff(now, last) / 1000.0)
        last = now
        ev = mpy_button.get_event()
        while ev is not None:
            if ev[0] == "click":
                return d.tap()
            ev = mpy_button.get_event()
        d.update(dt, read_pitch() if read_pitch else None)
        d.draw()
        pyxel.render_graphics()
        spent = time.ticks_diff(time.ticks_ms(), now)
        time.sleep_ms(max(15, frame_ms - spent))


def days_in_month(y, m):
    if m == 2:
        return 29 if y % 4 == 0 and (y % 100 != 0 or y % 400 == 0) else 28
    return 30 if m in (4, 6, 9, 11) else 31


class DatePicker:
    """Pick a date: [Year] [Month] [Day] [OK] [Today] [Cancel] under "Pick a date".
    With time=True, also [hour] [:minute], under "Pick a moment", and Today is Now.

    today      (y, m, d), or (y, m, d, h, mi) with time: the Today (Now) button
               picks it at once, and is grey while it's what's shown.
    shown      the same, what the app shows now (default today): the fields
               start here, and OK stays grey until they differ from it.
    order      the date fields' order, e.g. "YMD", "MDY" or "DMY" (the time,
               hour then minute, comes after).
    years      (first, last) offered.
    Other keyword arguments go to each Dialog (accent, palette_base, font, ...).

    Choosing a field opens "Pick a year" (month, day, hour, minute) with its
    values in a sliding list, starting at the field's value; choosing one goes
    back with the new value, focus on that field. A day past the month's end
    (31 Feb) becomes the month's last day. Hours run 00-23, minutes :00-:59.
    """
    TITLES = {"Y": "Pick a year", "M": "Pick a month", "D": "Pick a day",
              "h": "Pick an hour", "m": "Pick a minute"}
    KEYS = "YMDhm"          # positions in the value

    def __init__(self, today, shown=None, order="YMD", years=(1900, 2100), time=False, **kw):
        self.time = time
        n = 5 if time else 3
        self.today = tuple(today)[:n]
        self.shown = tuple(shown or today)[:n]
        self.value = list(self.shown)
        order = "".join(c for c in order.upper() if c in "YMD")
        self.order = (order if sorted(order) == ["D", "M", "Y"] else "YMD") + ("hm" if time else "")
        self.years = (min(years[0], today[0], self.shown[0]), max(years[1], today[0], self.shown[0]))
        self.title = "Pick a moment" if time else "Pick a date"
        self.kw = kw
        self.kw.setdefault("accent", 0x2D7DFF)
        self.kw.setdefault("pause_s", 1.0)    # "Pick a year" cuts off at "Pick a": scroll soon
        self.field = None
        self._main(0)

    # The current level's Dialog does the work.
    def update(self, dt, pitch=None):
        self.dialog.update(dt, pitch)

    def draw(self, clear=True):
        self.dialog.draw(clear)

    def step(self, d):
        self.dialog.step(d)

    def run(self, inp):
        """Shows the picker until it closes; returns what tap() did. inp: a mugui.Input."""
        return run(self, inp)

    @staticmethod
    def _text(f, v):
        return (MONTHS[v - 1] if f == "M" else "%02d" % v if f == "h" else
                ":%02d" % v if f == "m" else str(v))

    def _main(self, focus):
        self.field = None
        k = len(self.order)
        buttons = [self._text(f, self.value[self.KEYS.index(f)]) for f in self.order] \
            + ["OK", "Now" if self.time else "Today", "Cancel"]
        disabled = []
        if tuple(self.value) == self.shown:
            disabled.append(k)
        if self.today == self.shown:
            disabled.append(k + 1)
        self.dialog = Dialog(self.title, buttons, icon="calendar", default=focus,
                             disabled=disabled, **self.kw)

    def _values(self, f):
        y, m = self.value[0], self.value[1]
        if f == "Y":
            return list(range(self.years[0], self.years[1] + 1))
        if f == "M":
            return list(range(1, 13))
        if f == "D":
            return list(range(1, days_in_month(y, m) + 1))
        return list(range(24 if f == "h" else 60))

    def _list(self, f):
        self.field = f
        values = self._values(f)
        now = self.value[self.KEYS.index(f)]
        kw = dict(self.kw)
        kw.setdefault("repeat_fast_s", 0.1)
        kw.setdefault("pan_px_s", 240.0)
        self.dialog = Dialog(self.TITLES[f], [self._text(f, v) for v in values],
                             icon="calendar", default=values.index(now), center=True, **kw)
        self.choices = values

    def tap(self):
        """None while the picker stays open; ("ok", (y, m, d[, h, mi])) or ("cancel", None)."""
        n = self.dialog.tap()
        k = len(self.order)
        if self.field is not None:                    # a value list: take it, go back
            f = self.field
            self.value[self.KEYS.index(f)] = self.choices[n]
            self.value[2] = min(self.value[2], days_in_month(self.value[0], self.value[1]))
            self._main(self.order.index(f))
            return None
        if n < k:
            self._list(self.order[n])
            return None
        if n == k:
            return "ok", tuple(self.value)
        if n == k + 1:
            return "ok", self.today
        return "cancel", None
