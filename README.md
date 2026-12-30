# mugui

UI pieces for PixelMug S1 apps, in MicroPython: input, settings, dialogs and pickers,
in one look made for the mug's 32 × 16 LEDs, one touch pad and motion sensor.

![Input and settings in a small lamp app](previews/input-and-settings.gif)

Copy the `mugui` folder and `mugtext.py` into your app's `mpy/` folder and:

```python
import mugui

inp = mugui.Input()                                  # taps, tilt, shake; paces the frames
s = mugui.Settings("lamp", colour="Warm", party=False)   # remembered across redeploys

while True:
    dt = inp.frame()
    for e in inp.events:
        if e == "shake":
            s["party"] = not s["party"]                  # saved at once
        elif e == "double":
            mugui.SettingsMenu(s, [mugui.Choice("Colour", "colour", ("Warm", "Cool", "Rose")),
                                   mugui.Toggle("Party", "party")]).run(inp)
    ...                                              # draw, using inp.downhill, s["colour"]
```

[examples/lamp](examples/lamp/mpy/__main__.py) is a whole app using both (the GIF above).

**Every piece draws its text in Mug Sans** by default: the proportional font made for the
mug, which fits more on the screen than the mug's own 4 px font. It travels inside the `mugui`
folder (an app's own `fonts/mug-sans.mugfont.json` wins if it has one), so copying `mugui` and
`mugtext.py` is all it takes. Without `mugtext.py` it falls back to the mug's built-in 4 × 6
font; `font=mugui.BUILTIN` asks for that on purpose, and `font=` takes any other
`mugtext.Font`. The fonts, their editor and the build tool are in [`fonts/`](fonts).

Try it all without a mug in [mugsim](https://github.com/kimslawson/mugsim), and film demo
GIFs with [mugreel](https://github.com/kimslawson/mugreel).

## New to this? Step by step

1. **Start from a working app**: a PixelMug Studio project with an `mpy/` folder, or this
   repository's [examples/lamp](examples/lamp).
2. **Copy two things into `mpy/`**: the `mugui` folder and `mugtext.py`. That's all it
   needs (about 70 KB), and nothing is installed on the mug.
3. **Use one `mugui.Input` for everything the user does.** Call `inp.frame()` once each
   time round your loop: it reads the touch pad and the motion sensor, and pauses as the
   mug needs. Then look at `inp.events`.
4. **Try it without the mug** in [mugsim](https://github.com/kimslawson/mugsim):
   `python3 sim.py path/to/my-app`, then tap, tilt and shake in the browser.
5. **Send it to the mug** the way you deploy any app (PixelMug Studio runs it from the
   project folder).

## FAQ

**Do I have to use all of it?** No. Take what you need: `Input` alone, or a dialog alone.
Each piece works without the others.

**Why must every loop call `inp.frame()`?** The mug needs a short pause every time round
a loop, or PixelMug Studio loses touch with it and the app stops. `frame()` takes that
pause for you, and keeps the frames evenly paced.

**Holding the touch pad quits my app.** That's the mug's firmware, not mugui: a 1-second
hold always exits. Use taps, double taps and tilts for your controls.

**Do settings survive a redeploy?** Yes. `Settings` keeps them in the mug's NVS memory,
which outlasts a redeploy and firmware updates, but not a factory reset.

**The text doesn't fit.** Mug Sans already fits more than the mug's own font. Shorten the
words, or let a dialog scroll them. The designer page in [`fonts/`](fonts) shows what fits
on 32 × 16.

**Can I change the colours?** Yes: dialogs, menus and pickers take an `accent=` colour.

## Input

`inp = mugui.Input()` starts the motion sensor (if the mug has one) and `inp.frame()`, called
once a frame, pauses as long as the mug needs and then reads everything. It returns the seconds
since the last frame and fills in:

| | |
| --- | --- |
| `inp.events` | this frame's gestures: `"tap"`, `"double"`, `"triple"` (with `triple=True`), `"left"`, `"right"`, `"away"`, `"toward"` (tipped past `tilt_deg`, 12°; holding repeats after `repeat_first_s`, then every `repeat_s`), `"shake"`, `"spin"` |
| `inp.pitch`, `inp.roll` | degrees: + = rim tipped to the left / away from you (`None` without a sensor) |
| `inp.downhill` | `(x, y)` in g, where a ball would roll: x + = right, y + = down the screen |
| `inp.yaw` | degrees, the mug's turn on the table (0-360) |
| `inp.accel` | `(x, y, z)` in g; upright at rest it's `(0, 0, 1)` |
| `inp.pressed`, `inp.held_s` | a finger on the pad now, and for how long |

- **Taps:** the firmware reports a single tap 250 ms after the finger lifts (a second tap
  may follow). With `triple=True` a double tap waits `triple_s` (0.7 s) for a third.
- **Tilt steps** ignore wobbles: a tilt counts as let go only under 60 % of `tilt_deg`.
- **Shake:** the force on the mug swings past `shake_g` (0.8 g) above and below 1 g,
  `shake_jolts` (4) times within `shake_window_s` (1 s). Then it rests that long; keep
  shaking and another comes after.
- **Spin:** the mug turned a full circle on the table, one way, within `spin_s` (3 s).
  `spin_deg` (330°) counts as a full circle, since a hand turning a mug round tends to
  stop a little short. At least 85 % of the turning in that time must go the same way, and
  readings while the mug is tipped past 45° don't count. The Mug Launcher takes a spin, in
  any app, as "go home". Turn the mug by its body or handle, **without touching the pad**:
  a hand resting on the pad for 1 s is the firmware's quit (as on the first try on a real
  mug, 2026-12-27: likely, not proven). It worked on the mug once the pad was left alone.
  Twice that day, though, a turn in Mugtalk dropped the mug to its clock screen with the pad
  untouched and no Python error, so something below Python stopped it; not explained yet.
  `mugui.Input.log_turns = True` prints when a turn passes half a circle (the launcher sets
  it), so a log shows whether the turn was under way when something went wrong.
- `invert_x`, `invert_y` flip `downhill` if a game feels backwards; `frame_ms` (40) sets the pace.
- Holding the pad for 1 s quits the app: that's the firmware.

## Dialogs

| Built-in font (`font=mugui.BUILTIN`) | Mug Sans (the default) |
| --- | --- |
| ![tour](previews/tour.gif) | ![tour in Mug Sans](previews/mug-sans/tour.gif) |

```python
d = mugui.Dialog("Erase?", ("No", "Yes"), icon="warning", accent=0xFF3B5C)
choice = d.run(inp)                                  # or: mugui.ask("Erase?", ("No", "Yes"), inp=inp)

# or drive it yourself, every frame:
d.update(dt, inp.pitch)
d.draw()
# and on a tap:
choice = d.tap()          # index of the chosen button
```

- **Look:** black background, white content, one accent colour (per dialog) for the focused
  button. Buttons are filled with the label knocked out in black and 1-px rounded corners.
- **Icon:** 7 × 7, one colour: `warning`, `info`, `question`, `error`, `ok`, `mug`, `heart`,
  `calendar` or `settings` (the cog `SettingsMenu` uses); any other character of the Mug Moji
  font (`icon="★"`); your own (7 strings of `#` and `.`); or `None` for a full-width title.
  `icon_colour` tints it. The named icons are Mug Moji characters too (`mugui.ICONS` maps each
  name to its character, `mugui.icon_rows()` gives its rows), drawn from the font's one-colour
  shapes, so they live in one place: [`fonts/`](fonts). Mug Moji 5 has them at 5 × 5:
  `mugui.icon_rows(icon, size=5)` gives those, for small spots in an app's own drawing (Mug
  Hero's results cups are its mug). The package carries `mug-moji.mugfont.json` and
  `mug-moji5.mugfont.json` for them, as it carries Mug Sans; an app's own `fonts/` copies win.
  Apps' own icons live in Mug Moji too, in the Private Use Area: Labyrinth's maze (U+E001)
  and Mug Hero's note (U+E002).
- **Title:** up to 6 characters next to an icon (8 without) fit; longer titles scroll as a
  marquee: pinned for `pause_s` (3 s), smooth scroll at `scroll_px_s` (10 px/s) until the end
  shows, `pause_s` again, then back to the start. The window starts 1 px left of the text, so
  scrolling letters show as a sliver.
- **Buttons:** use the whole bottom row (rows 9-15). If they fit they're right-aligned;
  otherwise they hang off the right edge and the row pans to keep the focused button (and a
  peek of the next) in view. Labels show in full up to 7 characters.
- **Input:** tilt left/right past `select_deg` (10°) moves the focus one button; holding
  repeats every `repeat_s` (0.45 s). A tap chooses.
- **Disabled buttons:** `disabled=(3,)` draws button 3 grey (`grey`) and the focus skips it.
- **Sliding lists:** `center=True` keeps the focused button in the middle; `repeat_fast_s`
  speeds up a held tilt after three steps.
- **Font:** Mug Sans unless `font=` says otherwise: any `mugtext.Font`, or `mugui.BUILTIN` for
  the mug's 4 × 6 font. Mug Sans fits more in the title and on the buttons.
- **Palette:** uses indices `palette_base`..+3 (251-254 by default); pick free ones.

## Settings

```python
s = mugui.Settings("labyrinth", fiendish=False, shaded=True, speed=3)
s["shaded"]              # the saved value, else the default
s["shaded"] = False      # saved at once
s.reset()                # back to the defaults
```

Kept in the ESP32's NVS, which survives redeploys (files don't). Values are bools, ints,
floats or short strings; keys and the name are at most 15 characters (an NVS rule, checked
up front).

`mugui.SettingsMenu(s, items, title=, icon=, accent=, font=)` edits them, in the dialogs' look:

```python
menu = mugui.SettingsMenu(s, [
    mugui.Action("New maze", "new"),                    # closes the menu: run() returns "new"
    mugui.Toggle("Mode", "fiendish", "Classic", "Fiendish"),
    mugui.Choice("Speed", "speed", (1, 2, 3, 4, 5)),    # texts=(...) to show them differently
], title="Labyrinth", font=sans)
result = menu.run(inp)   # "done" (the Done button) or an Action's result
menu.changed             # the keys that changed
```

The settings' names are buttons, and the title shows the focused one's value (on [Mode]:
"Classic"). Tapping a toggle (or any choice of two) flips it where it is; tapping a longer
choice opens its values as a sliding list. Labyrinth's double-tap menu is one.

![A double tap opens the settings; on Mode the title says Classic, a tap flips it to Fiendish; Speed opens a sliding list, a tilt picks Speed 5; Done, and the app shows the new values](previews/settings.gif)

## Date picker

![A double tap opens the date picker over an app showing Dec 21 2026; the month and day are picked from sliding lists, and OK gives Oct 24](previews/date-picker.gif)

```python
p = mugui.DatePicker((2026, 12, 13), shown=(2026, 12, 13), order="MDY")
# every frame: p.update(dt, pitch); p.draw()
# on a tap:    result = p.tap()   # None while open, then ("ok", (y, m, d)) or ("cancel", None)
```

Calendar icon and "Pick a date" over `[Dec] [13] [2026] [OK] [Today] [Cancel]` (fields in
`order`). The fields start at `shown` (the date the app shows now) and OK is grey until they
differ from it, so it can't "pick" what's already there; Today picks today at once and is grey while today is
shown; Cancel always backs out. Choosing a field opens "Pick a month"
(year, day) with its values as a sliding list that starts on the current value; choosing
one goes back with it filled in. A day the new month lacks becomes its last day (31 Jan →
Feb 28). Years run 1900-2100 by default (`years=`). Titles start scrolling after 1 s, as
"Pick a month" cuts off at "Pick a". Used by the Moon calendar (double tap).

`time=True` makes it a date and time picker: "Pick a moment" over the date fields, then
`[15] [:30]` (hour 00-23, minute), `[OK] [Now] [Cancel]`; `today` / `shown` and the result
are `(y, m, d, h, mi)`. Used by Daylight Globe (double tap).

## Questions from a phone

![A question, "Coffee?", arrives over a running app; a tilt and a tap answer Yes, the app carries on, and the Bot gets {"id":"a7","b":1,"t":"Yes"}](previews/questions.gif)

```python
remote = mugui.Remote.install()   # once; later calls (an app inside a launcher) get the same one
inp = mugui.Input()               # each inp.frame() shows any question waiting
```

A phone (or a Bot) sends a question as text through `pushMessage`; the mug shows it as a
dialog over whatever is on the screen, the app paused underneath, and reports the button
chosen. Afterwards the screen and the dialog's palette entries are put back, the taps the
dialog used are dropped, and the app carries on where it was.

| Message | |
|---|---|
| `{"ask": {"id": "a7", "text": "Coffee?", "buttons": ["No", "Yes"], "icon": "question", "accent": "FFB000", "default": 1}}` | a question: only `text` is needed. Up to 8 buttons (default `["OK"]`), an icon from `mugui.ICONS` or `null`, the chosen button's colour, the button it starts on |
| `{"cancel": "a7"}` | take it down, or drop it if it's still waiting |
| `/ask Coffee? \| No \| Yes` | plain text works too (handy in mugsim) |

The answer goes up with `mpyvm_event.report(INFO, ...)`, which reaches the Bot and the
WebApp as an `mpyVmEvent`: `{"id":"a7","b":1,"t":"Yes"}` (the button's index from 0, and
its label), or `"b":-1` if it was taken down. The firmware keeps 63 bytes, so ids are cut
to 24 characters and the label is left out if it won't fit. Questions wait in line; one with
the id of one waiting replaces it. `install(others=fn)` passes the messages that aren't
questions on to `fn` (the Mug Launcher's `/run`). Used by
[Dialogue](../../pixelmug-apps/dialogue) (Holler on the mug) and the Mug Launcher. Apps can take other messages too: `remote.on("holler", fn)` calls `fn(value)` for `{"holler": value}` (`remote.off` stops it), and `remote.report(obj)` sends a small object up the way answers go (63 bytes of JSON at most).

`mugui.Input` calls `Input.between_frames(inp)` once a frame (class-wide); `install()`
sets it if nothing has. The dialog draws over the app with `pget`/`pset` and sets
palette entries 251-254, so an app that uses camera offsets or those entries should know.

## Fonts

[`fonts/`](fonts) has Mug Sans and the other mug fonts (Mug OEM, Mug LCD 5x7, the Mug Moji
colour symbols), a web editor for them, the build tool that makes mugtext's
`.mugfont.json` and BDF files, specimens of every font, and a designer page for laying out
text on a 32 × 16 mug. Where each font comes from, and its terms, is in
[fonts/NOTICE.md](fonts/NOTICE.md). Mug Sans is original work. Bubble's own Bot text fonts
aren't included, but [`fonts/tools/bubble/`](fonts/tools/bubble) fetches them for your use.

## Working on mugui

- **Tests:** `python3 -m unittest discover -s tests` runs the real code on mugreel's
  simulated mug. Clone [mugreel](https://github.com/kimslawson/mugreel) beside this
  repository, or `pip install` it.
- **Previews:** `make_previews.py` renders the dialog previews (needs ffmpeg):
  `previews/*.gif` in the built-in font as measured on the mug, and the same scenes in
  `previews/mug-sans/` (`tour`, `erase`, `marquee`, `buttons`, `no-icon`, `icons`).
  `make_reels.py` films mugui at work with mugreel (`previews/input-and-settings.gif`,
  `settings.gif`, `date-picker.gif`, `questions.gif`).
- **Where it's developed:** mugui and its fonts are developed in the authors' working
  repository, with the apps that use them, and mirrored here. There, `shared/mugui/` and
  `shared/fonts/` are the originals, and `shared/mugui/sync.py` copies the package into
  each app.

## License

MIT (see LICENSE), except some of the fonts: see [fonts/NOTICE.md](fonts/NOTICE.md).
