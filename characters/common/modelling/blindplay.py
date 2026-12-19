import math

import numpy as np
from mathutils import Vector

from common.modelling.gestures import Attitude, Gesture, Standing, StoopedWalk
from common.modelling.motions import blend_frames, ease, grip_frame

STAFF_BELOW_HAND = 1.22
STAFF_ABOVE_HAND = 0.46
MAP_HOLD = (0.196, -0.128, 1.120)
MAP_AXIS = (0.10, -0.10, 1.0)


def staff_frame(foot, hand):
    foot = Vector(foot)
    aside = (Vector((*hand, 0.0)) - Vector((foot.x, foot.y, 0.0))) / STAFF_BELOW_HAND
    axis = Vector((aside.x, aside.y, math.sqrt(max(0.05, 1 - aside.length_squared))))
    return grip_frame(foot + axis * STAFF_BELOW_HAND, axis, (0.2, -1, 0))


class BlindAttitude(Attitude):
    def extra_values(self):
        return {
            "spine": (11, 0, 0), "chest": (19, 0, 0), "neck": (8, 0, 0), "head": (-28, 3, 4),
            "left_wrist": (0.165, -0.205, 1.190), "left_elbow": (0.70, 0.35, -0.65), "left_hand": (0, 18, 0), "left_curl": (30, 36, 12),
            "staff_foot": (-0.285, -0.440, 0.0), "staff_hand": (-0.260, -0.385), "staff_elbow": (-0.55, 0.45, -0.90),
        }

    def place_hand(self, pose, label):
        if label == "L":
            super().place_hand(pose, label)
            return
        pose.curl("R", 64, 76, 30)
        pose.wrap_grip("R", staff_frame(self["staff_foot"], self["staff_hand"]), Vector(self["staff_elbow"]))


class BlindWalk(StoopedWalk):
    def __init__(self):
        super().__init__(BlindAttitude(head=(-25, 0, 0)))
        self.frames = 34
        self.stance = 0.66
        self.step_front = 0.17
        self.step_back = 0.23
        self.lift = 0.040
        self.strike_pitch = -7.0
        self.push_pitch = 24.0
        self.pelvis_drop = 0.034
        self.bob = 0.007
        self.sweep = 0.230
        self.ahead = -0.660
        self.refresh_speed()

    def apply(self, pose, frame):
        super().apply(pose, frame)
        turn = 2 * math.pi * frame / self.frames
        swing = math.sin(turn + 0.35)
        foot = (-0.060 + self.sweep * swing, self.ahead - 0.070 * (1 - swing**2), 0.012 + 0.030 * (1 - swing**2))
        probing = self.attitude.vary(staff_foot=foot, staff_hand=(-0.235 + 0.020 * swing, -0.400))
        probing.place_hand(pose, "R")
        pose.add_bend("head", yaw=-5 * swing)
        pose.solve()


class BlindHurry(BlindWalk):
    def __init__(self):
        super().__init__()
        self.name, self.frames = "run", 23
        self.stance = 0.56
        self.step_front = 0.22
        self.step_back = 0.30
        self.lift = 0.065
        self.pelvis_drop = 0.050
        self.bob = 0.014
        self.lean = 7.0
        self.sweep = 0.180
        self.ahead = -0.720
        self.refresh_speed()


class ReadRunes(Gesture):
    def __init__(self, calm):
        touching = calm.vary(left_wrist=(0.060, -0.365, 1.470), left_elbow=(0.45, 0.10, -0.95), left_hand=(-78, -24, 0), left_curl=(6, 10, 4), head=(-18, 10, -12), chest=(17, 0, -4))
        tracing = touching.vary(left_wrist=(0.215, -0.350, 1.455), head=(-18, 12, 4), chest=(17, 0, 3))
        lower = touching.vary(left_wrist=(0.085, -0.375, 1.370), head=(-12, 10, -8))
        ending = lower.vary(left_wrist=(0.230, -0.355, 1.355), left_curl=(16, 24, 8), head=(-12, 12, 6), chest=(17, 0, 4))
        super().__init__("read_runes", calm, [(16, touching), (22, touching), (44, tracing), (54, lower), (76, ending), (86, ending), (106, calm)])


class TouchGraft(Gesture):
    def __init__(self, calm):
        reaching = calm.vary(left_wrist=(0.120, -0.395, 1.285), left_elbow=(0.75, 0.25, -0.65), left_hand=(-62, 4, 0), left_curl=(8, 12, 4), head=(-8, 8, -4), chest=(20, 0, -4))
        feeling = reaching.vary(left_wrist=(0.085, -0.430, 1.270), left_curl=(26, 34, 14))
        stroking = feeling.vary(left_wrist=(0.135, -0.335, 1.255), left_curl=(20, 26, 10), head=(-6, 10, 2))
        knowing = reaching.vary(left_wrist=(0.140, -0.330, 1.290), left_curl=(30, 40, 16), head=(-26, 0, 8), chest=(14, 0, 0))
        super().__init__("touch_graft", calm, [(15, reaching), (22, feeling), (40, stroking), (50, feeling), (64, knowing), (80, knowing), (98, calm)])


class Listen(Gesture):
    def __init__(self, calm):
        cupped = calm.vary(left_wrist=(0.185, -0.130, 1.600), left_elbow=(0.55, -0.25, -0.90), left_hand=(-52, 8, 0), left_curl=(20, 26, 8), head=(-20, -12, -30), neck=(8, -4, -10), chest=(15, 0, -6))
        closer = cupped.vary(head=(-16, -16, -36), spine=(13, 0, 0))
        raised = calm.vary(left_wrist=(0.235, -0.250, 1.490), left_elbow=(0.35, 0.25, -1.00), left_hand=(-84, -12, 0), left_curl=(2, 4, 0), head=(-26, 0, 2))
        super().__init__("listen", calm, [(16, cupped), (30, cupped), (46, closer), (62, closer), (76, raised), (88, raised), (106, calm)])


class Warn(Gesture):
    def __init__(self, calm):
        lifted = calm.vary(staff_foot=(-0.285, -0.440, 0.115), left_wrist=(0.225, -0.265, 1.490), left_elbow=(0.35, 0.25, -1.00), left_hand=(-86, -14, 0), left_curl=(2, 4, 0), head=(-30, 0, 8), chest=(15, 0, 2))
        struck = lifted.vary(staff_foot=(-0.285, -0.440, 0.0), head=(-24, 0, 6), chest=(19, 0, 2))
        shaking = struck.vary(head=(-25, 0, -11), left_wrist=(0.195, -0.270, 1.490))
        back = struck.vary(head=(-25, 0, 12), left_wrist=(0.250, -0.265, 1.490))
        super().__init__("warn", calm, [(10, lifted), (14, struck), (21, lifted), (25, struck), (34, shaking), (43, back), (52, shaking), (62, struck), (80, calm)])


class OfferMap(Gesture):
    def __init__(self, calm):
        self.grab, self.put_back = 17, 88
        at_belt = calm.vary(left_wrist=(0.268, -0.085, 1.262), left_elbow=(0.80, 0.55, -0.10), left_hand=(-12, 6, 0), left_curl=(58, 68, 26), head=(-14, 4, 14), chest=(18, 0, 4))
        drawn = calm.vary(left_wrist=(0.260, -0.200, 1.400), left_elbow=(0.80, 0.40, -0.40), left_hand=(-20, 4, 0), left_curl=(62, 72, 28), head=(-22, 0, 8))
        offered = calm.vary(left_wrist=(0.120, -0.420, 1.350), left_elbow=(0.60, 0.30, -0.75), left_hand=(-26, -6, 0), left_curl=(62, 72, 28), head=(-28, 0, 0), chest=(17, 0, -5))
        super().__init__("offer_map", calm, [(14, at_belt), (20, at_belt), (30, drawn), (42, offered), (66, offered), (76, drawn), (86, at_belt), (91, at_belt), (108, calm)])

    def apply(self, pose, frame):
        super().apply(pose, frame)
        stored = pose.delta["hips"] @ grip_frame(MAP_HOLD, MAP_AXIS, (0.4, -0.9, 0))
        amount = ease((frame - self.grab) / 5) * ease((self.put_back + 2 - frame) / 5)
        held = blend_frames(stored, pose.matrix("grip.L"), amount)
        pose.fixed["map"] = held @ grip_frame(MAP_HOLD, MAP_AXIS, (0.4, -0.9, 0)).inverted()
        pose.solve()


def blind_motions():
    calm = BlindAttitude()
    return [Standing(calm), BlindWalk(), BlindHurry(), ReadRunes(calm), TouchGraft(calm), Listen(calm), OfferMap(calm), Warn(calm)]
