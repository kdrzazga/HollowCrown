import math

import numpy as np

from common.modelling.gestures import Attitude, Gesture, Standing, StoopedWalk
from common.modelling.motions import ease


class ToolHead:
    def __init__(self, skeleton, jaws, saw, needle, lens):
        self.jaws, self.saw, self.needle, self.lens = jaws, saw, needle, lens
        self.jaw_opening = 34.0
        self.saw_speed = 47.0
        self.needle_reach = 0.052
        self.lens_drop = 118.0
        for name, (place, axis) in self.hinges().items():
            skeleton.add_bone(name, place, np.asarray(place) + np.asarray(axis) * 0.05, "head" if name == "lens" else "hand.L")

    def hinges(self):
        jaws = {f"tool.jaw.{index}": jaw for index, jaw in enumerate(self.jaws)}
        return jaws | {"tool.saw": self.saw, "tool.needle": self.needle, "lens": self.lens}

    def saw_turns(self, poses):
        turns = np.cumsum([pose.openings.get("saw", 0.0) * self.saw_speed for pose in poses])
        whole = round(turns[-1] / 360) * 360
        return turns * whole / turns[-1] if whole else turns * 0

    def apply(self, motion, poses):
        for pose, turned in zip(poses, self.saw_turns(poses)):
            for index, (_, axis) in enumerate(self.jaws):
                pose.rotate_about(f"tool.jaw.{index}", axis, self.jaw_opening * pose.openings.get("jaws", 0.15))
            pose.rotate_about("tool.saw", self.saw[1], turned)
            pose.rotate("tool.needle", shift=np.asarray(self.needle[1]) * self.needle_reach * pose.openings.get("needle", 0.0))
            pose.rotate_about("lens", self.lens[1], self.lens_drop * pose.openings.get("lens", 0.0))
            pose.solve()


class SmithAttitude(Attitude):
    def extra_values(self):
        return {
            "spine": (2, 0, 0), "chest": (7, 0, 0), "neck": (4, 0, 0), "head": (-12, 0, 0),
            "left_wrist": (0.300, -0.285, 1.165), "left_elbow": (0.65, 0.60, -0.60), "left_hand": (0, 0, 0), "left_curl": (0, 0, 0),
            "right_wrist": (-0.262, -0.218, 1.105), "right_elbow": (-0.85, 0.65, -0.15), "right_hand": (10, 26, 0), "right_curl": (26, 34, 8),
            "jaws": (0.15,), "saw": (0.0,), "needle": (0.0,), "lens": (0.0,),
        }

    def place_hand(self, pose, label):
        super().place_hand(pose, label)
        if label == "L":
            for tool in ("jaws", "saw", "needle", "lens"):
                pose.openings[tool] = max(0.0, self[tool][0])


class SmithStanding(Standing):
    def apply(self, pose, frame):
        super().apply(pose, frame)
        click = sum(ease((frame - start) / 3) * ease((start + 9 - frame) / 4) for start in (40, 52))
        pose.openings["jaws"] = 0.15 + 0.50 * click


class SmithWalk(StoopedWalk):
    def __init__(self, attitude):
        super().__init__(attitude)
        self.frames = 32
        self.step_front = 0.26
        self.step_back = 0.32
        self.sway = 0.030
        self.hip_roll = 4.5
        self.arm_base = -6.0
        self.arm_spread = 12.0
        self.arm_swing = 15.0
        self.refresh_speed()


class SmithHurry(SmithWalk):
    def __init__(self, attitude):
        super().__init__(attitude)
        self.name, self.frames = "run", 22
        self.stance = 0.50
        self.step_front = 0.30
        self.step_back = 0.40
        self.lift = 0.090
        self.pelvis_drop = 0.045
        self.bob = 0.018
        self.lean = 7.0
        self.arm_swing = 24.0
        self.elbow = 55.0
        self.refresh_speed()


class Inspect(Gesture):
    def __init__(self, calm):
        touching = calm.vary(right_wrist=(-0.170, -0.095, 1.775), right_elbow=(-0.95, -0.15, -0.30), right_hand=(-20, 4, 0), right_curl=(30, 38, 12), head=(-2, 0, 0))
        lowered = touching.vary(lens=(1,), right_wrist=(-0.175, -0.120, 1.705))
        peering = calm.vary(
            lens=(1,), spine=(9, 0, 0), chest=(16, 0, 4), neck=(8, 0, 0), head=(-14, 6, 6), right_wrist=(-0.200, -0.395, 1.270), right_elbow=(-0.80, 0.35, -0.65), right_hand=(66, -4, 0), right_curl=(18, 24, 6),
            left_wrist=(0.235, -0.330, 1.190), jaws=(0.35,),
        )
        turning = peering.vary(head=(-12, -9, -8), chest=(17, 0, -4), right_wrist=(-0.170, -0.410, 1.285), right_hand=(30, 4, 0))
        super().__init__("inspect", calm, [(15, touching), (19, touching), (27, lowered), (42, peering), (56, peering), (70, turning), (84, turning), (100, lowered), (110, touching), (126, calm)])


class TestTools(Gesture):
    def __init__(self, calm):
        raised = calm.vary(left_wrist=(0.225, -0.345, 1.370), left_elbow=(0.80, 0.30, -0.65), left_hand=(-20, 0, 0), head=(-6, -6, 18), chest=(4, 0, 5), jaws=(0.1,))
        opened, shut = raised.vary(jaws=(1,)), raised.vary(jaws=(0,))
        stabbing = raised.vary(needle=(1,), left_hand=(20, 0, 0))
        sawing = raised.vary(saw=(1,), left_wrist=(0.205, -0.375, 1.390), left_hand=(34, 0, 0), head=(-10, -10, 16))
        proud = raised.vary(head=(-18, 6, -4), chest=(0, 0, 0))
        super().__init__("test_tools", calm, [(16, raised), (21, opened), (25, shut), (30, opened), (34, shut), (42, stabbing), (46, stabbing), (54, raised), (62, sawing), (86, sawing), (98, proud), (112, proud), (130, calm)])


class Operate(Gesture):
    def __init__(self, calm):
        bent = calm.vary(
            lens=(1,), spine=(13, 0, 0), chest=(20, 0, -3), neck=(10, 0, 0), head=(-6, 0, 0),
            left_wrist=(0.175, -0.390, 1.205), left_elbow=(0.85, 0.40, -0.45), jaws=(0.4,),
            right_wrist=(-0.135, -0.395, 1.215), right_elbow=(-0.85, 0.40, -0.45), right_hand=(20, 8, 0), right_curl=(34, 44, 22),
        )
        pricking = bent.vary(needle=(1,), left_wrist=(0.165, -0.405, 1.190))
        gripping = bent.vary(jaws=(0.0,), left_wrist=(0.160, -0.410, 1.185), right_wrist=(-0.150, -0.385, 1.215))
        twisting = gripping.vary(left_hand=(46, 0, 0), head=(-5, 8, 6))
        pulled = gripping.vary(left_wrist=(0.215, -0.370, 1.345), left_hand=(-30, 0, 0), spine=(6, 0, 0), chest=(9, 0, 3), head=(-8, 0, 16))
        dropped = pulled.vary(jaws=(1,), left_wrist=(0.285, -0.330, 1.260), head=(-2, 0, 22))
        super().__init__("operate", calm, [(20, bent), (27, pricking), (32, bent), (38, pricking), (43, bent), (50, gripping), (62, twisting), (74, gripping), (84, pulled), (104, pulled), (112, dropped), (122, dropped), (144, calm)])


class NamePrice(Gesture):
    def __init__(self, calm):
        offered = calm.vary(right_wrist=(-0.230, -0.385, 1.225), right_elbow=(-0.70, 0.45, -0.75), right_hand=(82, -10, 0), right_curl=(10, 14, -4), head=(-12, 8, -5), chest=(8, 0, 5))
        closing = offered.vary(right_curl=(52, 62, 24), right_wrist=(-0.230, -0.370, 1.255))
        clicking = offered.vary(jaws=(0.9,))
        super().__init__("name_price", calm, [(15, offered), (22, closing), (29, offered), (36, closing), (44, offered), (50, clicking), (54, offered), (59, clicking), (64, offered), (82, calm)])


class Laugh(Gesture):
    def __init__(self, calm):
        holding = calm.vary(right_wrist=(-0.115, -0.290, 1.150), right_elbow=(-0.90, 0.30, -0.35), right_hand=(0, 30, 0), right_curl=(22, 28, 4), head=(-20, 0, 0), chest=(0, 0, 0), spine=(-2, 0, 0))
        back = holding.vary(head=(-30, 4, 4), chest=(-6, 0, 0), spine=(-4, 0, 0), left_wrist=(0.310, -0.270, 1.195), jaws=(0.8,))
        wiping = calm.vary(right_wrist=(-0.128, -0.215, 1.685), right_elbow=(-0.85, 0.00, -0.80), right_hand=(-30, 4, 0), right_curl=(56, 66, 22), head=(2, -4, -6), chest=(10, 0, 0))
        super().__init__("laugh", calm, [(14, holding), (20, back), (60, back), (68, holding), (82, wiping), (94, wiping), (112, calm)])

    def apply(self, pose, frame):
        super().apply(pose, frame)
        shaking = ease((frame - 16) / 6) * ease((70 - frame) / 12)
        beat = math.sin(frame * 2 * math.pi / 8)
        attitude = self.attitude_at(frame)
        pitch, roll, yaw = attitude["chest"]
        shaken = attitude.vary(chest=(pitch + 2.6 * shaking * beat, roll, yaw))
        for name in ("spine", "chest", "neck", "head"):
            pose.local.pop(name, None)
        self.base.apply(pose, frame)
        shaken.apply(pose)


def smith_motions():
    calm = SmithAttitude()
    return [SmithStanding(calm), SmithWalk(calm), SmithHurry(calm), Inspect(calm), TestTools(calm), Operate(calm), NamePrice(calm), Laugh(calm)]
