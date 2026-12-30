# mugui.input: the mug's touch pad and motion sensor, read once a frame.
#
#   inp = mugui.Input()
#   while True:
#       dt = inp.frame()          # pauses (the mug needs one every frame), then reads
#       for e in inp.events:      # what happened since the last frame:
#           ...                   #   "tap", "double", "triple" (triple=True)
#                                 #   "left", "right", "away", "toward": the mug tipped
#                                 #     past tilt_deg that way; holding it repeats
#                                 #   "shake"
#                                 #   "spin": turned a full circle on the table
#       inp.pitch, inp.roll       # degrees: + = rim tipped left / away from you (None
#                                 #   without a sensor). For dialogs: d.update(dt, inp.pitch)
#       inp.yaw                   # degrees, the mug's turn on the table (0-360)
#       inp.downhill              # (x, y) in g, where a ball would roll: x + = right,
#                                 #   y + = down the screen; 0.34 is a 20 degree tip
#       inp.accel                 # (x, y, z) in g; upright at rest (0, 0, 1)
#       inp.pressed, inp.held_s   # a finger on the pad now, and for how long
#
# Taps: the firmware reports a single tap 250 ms after the finger lifts (in case
# a second one follows) and a double on the second tap. With triple=True a
# double waits triple_s (0.7 s) for a third tap, so "double" comes that much
# later; "triple" comes 250 ms after the third.
#
# Tilt steps (for stepping through things, like Flags): past tilt_deg one event,
# then after repeat_first_s another every repeat_s while held (every
# repeat_fast_s after three, if set). Back under 60 % of tilt_deg counts as let go.
#
# Shake: the force on the mug swings past shake_g above and below 1 g, the
# opposite way each time, shake_jolts times within shake_window_s. Then it
# rests for shake_window_s; keep shaking and another comes after that.
#
# Spin: the mug turned a full circle on the table, one way, within spin_s (3 s).
# spin_deg (330) is how far counts as a full circle: a hand turning a mug round
# tends to stop a little short. It must be smooth: at least 85 % of the turning in
# that time went the same way. Readings while the mug is tipped past 45 degrees don't count (yaw
# jumps near the sideways), nor do jumps of over 90 degrees in one frame (a glitch).
# The Mug Launcher takes a spin, in any app, as "go home".
#
# Holding the pad for 1 s quits the app: that's the firmware, not mugui.
#
# Input.between_frames: a function every Input calls once a frame, after the
# pause, with the Input (class-wide, normally None). A launcher sets it to stop
# the app it's running at a clean point, by raising an exception the app doesn't
# catch; mugui.Remote uses it to show a question over the app, which waits.
#
# Part of the mugui package; canonical copy shared/mugui/mugui/.

import math
import time


class Input:
    between_frames = None
    log_turns = False          # print when a turn passes half a circle (for chasing problems)

    def __init__(self, frame_ms=40, triple=False, tilt_deg=12.0, repeat_first_s=0.6,
                 repeat_s=0.3, repeat_fast_s=None, shake_g=0.8, shake_jolts=4,
                 shake_window_s=1.0, triple_s=0.7, invert_x=False, invert_y=False,
                 sensor=True, min_pause_ms=15, spin_deg=330.0, spin_s=3.0):
        """invert_x / invert_y flip downhill (not pitch and roll), if a game feels
        backwards. sensor=False: don't start the motion sensor. min_pause_ms: the
        least frame() sleeps, however long the frame took (raise it after heavy
        drawing: the mug's firmware needs the time). frame_ms and min_pause_ms
        can be changed at any time."""
        import mpy_button
        self.button = mpy_button
        self.frame_ms, self.min_pause_ms, self.triple = frame_ms, min_pause_ms, triple
        self.tilt_deg, self.repeat_first_s = tilt_deg, repeat_first_s
        self.repeat_s, self.repeat_fast_s = repeat_s, repeat_fast_s
        self.shake_g, self.shake_jolts, self.shake_window_s = shake_g, shake_jolts, shake_window_s
        self.triple_ms = int(triple_s * 1000)
        self.invert_x, self.invert_y = invert_x, invert_y
        self.spin_deg, self.spin_ms = spin_deg, int(spin_s * 1000)
        self.yaw = None
        self._turns, self._last_yaw = [], None          # (ticks, degrees turned) per frame
        self._half = False                              # this turn has passed 180 (log_turns)
        self.events = []
        self.dt = 0.0
        self.pitch = self.roll = self.accel = None
        self.downhill = (0.0, 0.0)
        self.pressed, self.held_s = False, 0.0
        self.g = None
        if sensor:
            try:
                import g_sensor
                if g_sensor.init():
                    deadline = time.ticks_add(time.ticks_ms(), 3000)
                    while g_sensor.is_ready() != g_sensor.STATUS_OK and \
                            time.ticks_diff(deadline, time.ticks_ms()) > 0:
                        time.sleep_ms(20)
                    self.g = g_sensor
            except Exception as error:
                print("mugui: no motion sensor (%s)" % error)
        self._steps = {"x": [None, 0.0, 0], "y": [None, 0.0, 0]}   # direction, held s, repeats
        self._double_at = None
        self._jolts, self._over, self._calm_until = [], 0, 0
        self._last = self._start = time.ticks_ms()
        self.clear()

    def frame(self):
        """Waits out the rest of the frame (at least min_pause_ms: the mug needs it),
        then reads the pad and the sensor. Returns the seconds since the last
        frame (at most 0.25, so a long pause doesn't send things flying)."""
        spent = time.ticks_diff(time.ticks_ms(), self._start)
        time.sleep_ms(max(self.min_pause_ms, self.frame_ms - spent))
        hook = Input.between_frames
        if hook is not None:
            hook(self)
        now = time.ticks_ms()
        self.dt = min(0.25, time.ticks_diff(now, self._last) / 1000.0)
        self._last = self._start = now
        self.events = []
        self._touches(now)
        self._motion(now)
        return self.dt

    def clear(self):
        """Forget taps not yet reported (say, after a dialog closes)."""
        self.button.clear()
        self._double_at = None

    def close(self):
        if self.g is not None:
            self.g.deinit()
            self.g = None

    # ---- the pad

    def _touches(self, now):
        e = self.button.get()
        while e is not None:
            if e == "click":
                if self._double_at is not None:
                    self._double_at = None
                    self.events.append("triple")
                else:
                    self.events.append("tap")
            elif e == "double":
                if self.triple:
                    self._double_at = now
                else:
                    self.events.append("double")
            e = self.button.get()
        if self._double_at is not None and time.ticks_diff(now, self._double_at) >= self.triple_ms:
            self._double_at = None
            self.events.append("double")
        self.pressed = bool(self.button.is_pressed())
        self.held_s = self.held_s + self.dt if self.pressed else 0.0

    # ---- the motion sensor

    def _motion(self, now):
        if self.g is None:
            return
        try:
            yaw, pitch, roll = self.g.get_euler()
            ax, ay, az = self.g.get_accel()
        except (RuntimeError, OSError):
            return                                      # a missed reading: keep the last one
        self.pitch, self.roll, self.accel = pitch, roll, (ax, ay, az)
        # Tipping the rim left reads -x, away from you +y; downhill is where a ball
        # would go: left, and up the screen.
        self.downhill = (-ax if self.invert_x else ax, ay if self.invert_y else -ay)
        self._step("x", pitch, "left", "right")
        self._step("y", roll, "away", "toward")
        self._shake(now, math.sqrt(ax * ax + ay * ay + az * az) - 1.0)
        self._spin(now, yaw, pitch, roll)

    def _spin(self, now, yaw, pitch, roll):
        self.yaw = yaw % 360.0
        last, self._last_yaw = self._last_yaw, yaw
        if last is None or abs(pitch) > 45 or abs(roll) > 45:
            self._turns, self._half = [], False         # tipped over: start again
            return
        d = (yaw - last + 180.0) % 360.0 - 180.0         # the turn since the last frame
        if abs(d) > 90:
            return                                      # a jump, not a turn
        turns = self._turns
        turns.append((now, d))
        while turns and time.ticks_diff(now, turns[0][0]) > self.spin_ms:
            turns.pop(0)
        net = sum(t[1] for t in turns)
        gross = sum(abs(t[1]) for t in turns)
        if Input.log_turns:
            if abs(net) >= 180 and not self._half:
                self._half = True
                print("mugui: turned %d degrees" % net)
            elif abs(net) < 90:
                self._half = False
        if abs(net) >= self.spin_deg and abs(net) >= 0.85 * gross:
            self.events.append("spin")
            self._turns, self._half = [], False         # one spin, not one per frame after

    def _step(self, axis, angle, plus, minus):
        state = self._steps[axis]
        held = state[0]
        if held == plus and angle > self.tilt_deg * 0.6 or held == minus and angle < -self.tilt_deg * 0.6:
            d = held
        else:
            d = plus if angle > self.tilt_deg else minus if angle < -self.tilt_deg else None
        if d != held:
            state[0], state[1], state[2] = d, 0.0, 0
            if d:
                self.events.append(d)
            return
        if d is None:
            return
        state[1] += self.dt
        while True:
            every = self.repeat_first_s if state[2] == 0 else \
                self.repeat_fast_s if self.repeat_fast_s and state[2] >= 3 else self.repeat_s
            if state[1] < every:
                break
            state[1] -= every
            state[2] += 1
            self.events.append(d)

    def _shake(self, now, d):
        if abs(d) > self.shake_g:
            sign = 1 if d > 0 else -1
            if sign != self._over:
                self._jolts.append(now)
                self._over = sign
        elif abs(d) < 0.3:
            self._over = 0                              # settled: the next push either way counts
        window = int(self.shake_window_s * 1000)
        if time.ticks_diff(now, self._calm_until) < 0:
            self._jolts = []                            # just shaken: these don't count
        self._jolts = [t for t in self._jolts if time.ticks_diff(now, t) <= window]
        if len(self._jolts) >= self.shake_jolts:
            self._jolts = []
            self._calm_until = time.ticks_add(now, window)   # one shake, not several
            self.events.append("shake")
