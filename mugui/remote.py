# Remote dialogs: a phone (or a Bot) asks a question with buttons, the mug shows
# it as a mugui Dialog over whatever is on the screen, and reports the button
# the mug's user chose. The app underneath is paused while it's up, and carries
# on afterwards exactly where it was.
#
#   remote = mugui.Remote.install()   # listens for messages, once (a launcher may have already)
#   inp = mugui.Input()               # every Input frame shows any question that's waiting
#
# The question arrives as text through mpy_message (the Bot's or WebApp's
# pushMessage):
#
#   {"ask": {"id": "a7", "text": "Coffee?", "buttons": ["No", "Yes"],
#            "icon": "question", "accent": "FFB000", "default": 1}}
#   {"cancel": "a7"}                  # take it down (or forget it if it's still waiting)
#   /ask Coffee? | No | Yes           # plain text works too (handy in mugsim)
#
# Only "text" is needed. buttons: up to 8 (default ["OK"]); icon: one of
# mugui.ICONS, or null for none (default "question"); accent: the chosen
# button's colour; default: the button that starts focused. Questions wait in
# line, oldest first; one with the id of one waiting replaces it.
#
# The answer goes back with mpyvm_event.report(INFO, ...), which reaches the Bot
# and the WebApp as an mpyVmEvent. The firmware keeps 63 bytes, so it's short:
#
#   {"id":"a7","b":1,"t":"Yes"}       # button 1 (counting from 0), and its label
#   {"id":"a7","b":-1}                # taken down by a cancel
#
# (the label is left out if it would make the answer too long; ids are cut to 24.)
#
# Other JSON messages can go to the app: remote.on("holler", fn) calls fn(value)
# for {"holler": value}; remote.off("holler") stops it. remote.report(obj) sends a
# small object up the same way answers go (63 bytes of JSON at most).
#
# Part of the mugui package; canonical copy shared/mugui/mugui/.

import json

import micropyxel as pyxel

from .dialog import ICONS, Dialog
from .input import Input

W, H = 32, 16
MAX_REPLY = 63            # bytes the firmware keeps of a report's message
MAX_BUTTONS = 8
DIALOG_SLOTS = (251, 252, 253, 254)   # the palette entries a Dialog sets
_plain = 0                # ids for plain-text questions: q1, q2, ...


def colour(value, default):
    """'FFB000', '#ffb000' or 0xFFB000 -> 0xFFB000; default if it isn't one."""
    try:
        if isinstance(value, str):
            value = int(value.lstrip("#"), 16)
        return int(value) & 0xFFFFFF
    except (TypeError, ValueError):
        return default


def parse(text):
    """("ask", {...}), ("cancel", id) or None for a message that isn't one."""
    try:
        data = json.loads(text)
    except (ValueError, TypeError):
        data = None
        words = str(text).strip()
        if words.lower().startswith(("/ask ", "ask ")):           # /ask Question? | No | Yes
            parts = [p.strip() for p in words.split(None, 1)[1].split("|")]
            global _plain
            _plain += 1
            data = {"ask": {"id": "q%d" % _plain, "text": parts[0], "buttons": parts[1:] or ["OK"]}}
        if data is None:
            return None
    if not isinstance(data, dict):
        return None
    if "cancel" in data:
        return "cancel", str(data["cancel"])[:24]
    a = data.get("ask")
    if not isinstance(a, dict) or not str(a.get("text", "")).strip():
        return None
    buttons = a.get("buttons") or ["OK"]
    if isinstance(buttons, str):
        buttons = [buttons]
    buttons = [str(b)[:24] for b in buttons if str(b).strip()][:MAX_BUTTONS] or ["OK"]
    icon = a.get("icon", "question")
    if icon not in ICONS:
        icon = None
    try:
        default = max(0, min(len(buttons) - 1, int(a.get("default", 0))))
    except (TypeError, ValueError):
        default = 0
    return "ask", {"id": str(a.get("id", ""))[:24], "text": " ".join(str(a["text"]).split())[:120],
                   "buttons": buttons, "icon": icon, "default": default,
                   "accent": colour(a.get("accent"), 0x7FD4FF)}


def report(obj):
    """Sends a small object (63 bytes of JSON at most) up to the Bot and the WebApp
    as an mpyVmEvent. Returns the text sent, or None if it's too long."""
    text = json.dumps(obj, separators=(",", ":"))
    if len(text.encode()) > MAX_REPLY:
        print("Remote: too long to report (%d bytes): %s" % (len(text.encode()), text))
        return None
    try:
        import mpyvm_event
        mpyvm_event.report(mpyvm_event.INFO, 0, text)
    except Exception as e:          # no mpyvm_event (a desktop test): the log still has it
        print("Remote: couldn't report (%s)" % e)
    return text


def reply(ask_id, button, label=None):
    """Tells the phone which button was chosen (-1: taken down). Returns the text sent."""
    msg = {"id": ask_id, "b": button}
    if label is not None:
        msg["t"] = label
    text = json.dumps(msg, separators=(",", ":"))
    while len(text.encode()) > MAX_REPLY and "t" in msg:    # too long: no label
        del msg["t"]
        text = json.dumps(msg, separators=(",", ":"))
    report(msg)
    print("Remote: answered %s" % text)
    return text


class Remote:
    shared = None           # the one that's listening

    @classmethod
    def install(cls, others=None):
        """Starts listening for questions (once; later calls get the same Remote).
        others(text) gets the messages that aren't questions, such as a launcher's
        /run. Also sets Input.between_frames, unless something already has."""
        if cls.shared is None:
            cls.shared = cls(others)
            try:
                import mpy_message
                mpy_message.onMessage(cls.shared.on_message)
            except ImportError:
                print("Remote: no mpy_message here; questions can't arrive")
            if Input.between_frames is None:
                Input.between_frames = cls.shared.between_frames
        return cls.shared

    def __init__(self, others=None):
        self.others = others
        self.waiting = []           # questions not shown yet, oldest first
        self.showing = None         # the one on the screen
        self.cancelled = False      # the one on the screen was taken down
        self.last = None            # (question, answer label) of the last one answered
        self.answered = 0
        self.handlers = {}          # key -> fn(value), for {"key": value} messages

    def on_message(self, *args):
        """mpy_message's callback. On the mug (firmware 01.01.0143, 2026-12-27) the
        firmware calls it with one argument, the Bot's pushMessage text as a str.
        Taking the last argument, and decoding bytes, also covers other forms."""
        text = args[-1] if args else ""
        if isinstance(text, (bytes, bytearray)):
            text = bytes(text).decode()
        text = str(text).strip()
        if self.handle(text) or self.dispatch(text):
            return
        if self.others is not None:
            self.others(text)
        else:
            print("Remote: not a question, ignored: %r" % text)

    def on(self, key, fn):
        """fn(value) for each {"key": value} message, until off(key)."""
        self.handlers[key] = fn

    def off(self, key):
        self.handlers.pop(key, None)

    def report(self, obj):
        return report(obj)

    def dispatch(self, text):
        """True if the message was {"key": value} for a handler (now called)."""
        if not self.handlers or not text.startswith("{"):
            return False
        try:
            data = json.loads(text)
        except ValueError:
            return False
        if not isinstance(data, dict):
            return False
        for key, fn in self.handlers.items():
            if key in data:
                try:
                    fn(data[key])
                except Exception as e:
                    print("Remote: %s handler failed: %s" % (key, e))
                return True
        return False

    def handle(self, text):
        """True if the message was a question or a cancel (and has been dealt with)."""
        got = parse(text)
        if got is None:
            return False
        kind, value = got
        if kind == "cancel":
            if self.showing is not None and self.showing["id"] == value:
                self.cancelled = True
            before = len(self.waiting)
            self.waiting = [a for a in self.waiting if a["id"] != value]
            if len(self.waiting) < before:
                reply(value, -1)
            print("Remote: cancel %s" % value)
            return True
        self.waiting = [a for a in self.waiting if not (value["id"] and a["id"] == value["id"])]
        self.waiting.append(value)
        print("Remote: question %r %s" % (value["text"], value["buttons"]))
        return True

    def between_frames(self, inp):
        """Input's hook: shows what's waiting, over the app (which is paused)."""
        if self.showing is None and self.waiting:
            self.show(inp)

    def show(self, inp):
        """Shows the questions waiting, one after another, then puts the screen
        and the dialog's palette entries back and drops the taps they used."""
        saved = [pyxel.pget(x, y) for y in range(H) for x in range(W)]
        palette = [pyxel.color_rgb(i) for i in DIALOG_SLOTS]
        try:
            while self.waiting:
                self.showing, self.cancelled = self.waiting.pop(0), False
                self._ask(self.showing, inp)
        finally:
            self.showing = None
            pyxel.set_palette([(r << 16) | (g << 8) | b for r, g, b in palette], DIALOG_SLOTS[0])
            for i, c in enumerate(saved):
                pyxel.pset(i % W, i // W, c)
            pyxel.render_graphics()
            inp.clear()
            inp.events = []

    def _ask(self, a, inp):
        d = Dialog(a["text"], a["buttons"], icon=a["icon"], default=a["default"], accent=a["accent"],
                   pause_s=1.5, scroll_px_s=14.0)
        inp.clear()
        while True:
            dt = inp.frame()        # this hook again: it does nothing while one is showing
            if self.cancelled:
                print("Remote: %s taken down" % a["id"])
                reply(a["id"], -1)
                return
            for e in inp.events:
                if e == "tap":
                    n = d.tap()
                    self.last, self.answered = (a["text"], a["buttons"][n]), self.answered + 1
                    reply(a["id"], n, a["buttons"][n])
                    return
            d.update(dt, inp.pitch)
            d.draw()
            pyxel.render_graphics()
