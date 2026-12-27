#!/usr/bin/env python3
"""Film mugui's example apps with mugreel: previews/*.gif.

    python3 -B make_reels.py            (from the mugui folder; needs mugreel)

Each run copies the current package into a copy of the example, so the GIFs show the
package as it is now.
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


def example(name):
    """A copy of examples/<name> with mugui in it."""
    tmp = tempfile.mkdtemp()
    shutil.copytree(os.path.join(HERE, "examples", name, "mpy"), os.path.join(tmp, "mpy"))
    shutil.rmtree(os.path.join(tmp, "mpy", "mugui"), ignore_errors=True)    # the current one, synced or not
    shutil.copytree(os.path.join(HERE, "mugui"), os.path.join(tmp, "mpy", "mugui"))
    return tmp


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


if __name__ == "__main__":
    lamp()
