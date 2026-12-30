# mugui: UI pieces for PixelMug apps (32 x 16 LEDs, one touch pad, a motion sensor).
#
#   import mugui
#   inp = mugui.Input()                                   # input.py: taps, tilt, shake, pacing
#   s = mugui.Settings("myapp", sound=True)               # settings.py: kept across redeploys
#   mugui.SettingsMenu(s, [mugui.Toggle("Sound", "sound")]).run(inp)
#   mugui.ask("Erase?", ("No", "Yes"), inp=inp)           # dialog.py: dialogs, date picker
#   mugui.Remote.install()                                # remote.py: questions from a phone
#
# Copy the mugui folder and mugtext.py into your app's mpy/ folder. Text is in Mug
# Sans and the icons come from Mug Moji (both font files are in the folder); without
# mugtext.py the text is in the mug's own font.
#
# Canonical copy: shared/mugui/mugui/ (shared/mugui/sync.py copies it into apps).

from .dialog import BUILTIN, ICONS, MONTHS, DatePicker, Dialog, ask, days_in_month, default_font, icon_rows, run, text_width
from .input import Input
from .remote import Remote
from .settings import Action, Choice, Settings, SettingsMenu, Toggle

__version__ = "0.3.0"
