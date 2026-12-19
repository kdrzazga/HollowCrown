import numpy as np
from mathutils import Vector

from common.modelling.motions import Idle, Motion, Walk
from common.modelling.sculpting import monotone_curve


class Attitude:
    def __init__(self, **changes):
        self.values = {
            "spine": (6.0, 0.0, 0.0), "chest": (12.0, 0.0, 0.0), "neck": (5.0, 0.0, 0.0), "head": (-18.0, 0.0, 0.0),
            "left_wrist": (0.200, -0.245, 1.265), "left_elbow": (0.45, 0.25, -0.95), "left_hand": (0.0, 30.0, 0.0), "left_curl": (42.0, 48.0, 18.0),
            "right_wrist": (-0.335, -0.196, 1.022), "right_elbow": (-0.30, 1.00, 0.00), "right_hand": (0.0, 4.0, 0.0), "right_curl": (16.0, 22.0, 6.0),
        }
        self.values |= self.extra_values()
        unknown = set(changes) - set(self.values)
        if unknown:
            raise ValueError(f"Unknown attitude fields: {sorted(unknown)}")
        self.values |= {name: tuple(map(float, value)) for name, value in changes.items()}

    def extra_values(self):
        return {}

    def __getitem__(self, name):
        return self.values[name]

    def vary(self, **changes):
        return type(self)(**{**self.values, **changes})

    def bend_body(self, pose):
        for name in ("spine", "chest", "neck", "head"):
            pose.add_bend(name, *self[name])
        pose.solve()

    def place_hand(self, pose, label):
        side = "left" if label == "L" else "right"
        chest = pose.delta["chest"]
        wrist, elbow = (np.array(self[f"{side}_{part}"]) for part in ("wrist", "elbow"))
        pose.place_wrist(label, chest @ Vector(wrist), elbow, *self[f"{side}_hand"])
        pose.curl(label, *self[f"{side}_curl"])

    def apply(self, pose):
        self.bend_body(pose)
        for label in "LR":
            self.place_hand(pose, label)
        pose.solve()


class Standing(Motion):
    def __init__(self, attitude):
        super().__init__("idle", 120, True)
        self.base = Idle()
        self.attitude = attitude

    def apply(self, pose, frame):
        self.base.apply(pose, frame)
        self.attitude.apply(pose)


class StoopedWalk(Walk):
    def __init__(self, attitude):
        super().__init__()
        self.attitude = attitude
        self.stance = 0.64
        self.step_front = 0.23
        self.step_back = 0.28
        self.lift = 0.045
        self.strike_pitch = -12.0
        self.push_pitch = 28.0
        self.pelvis_drop = 0.030
        self.bob = 0.009
        self.sway = 0.026
        self.hip_yaw = 4.0
        self.hip_roll = 4.0
        self.chest_yaw = 3.0
        self.arm_base = -15.0
        self.arm_swing = 13.0
        self.arm_spread = 5.0
        self.elbow = 16.0
        self.elbow_swing = 6.0
        self.refresh_speed()

    def apply(self, pose, frame):
        super().apply(pose, frame)
        self.attitude.bend_body(pose)
        self.attitude.place_hand(pose, "L")
        pose.solve()


class StoopedHurry(StoopedWalk):
    def __init__(self, attitude):
        super().__init__(attitude)
        self.name, self.frames = "run", 22
        self.stance = 0.54
        self.step_front = 0.27
        self.step_back = 0.34
        self.lift = 0.075
        self.pelvis_drop = 0.045
        self.bob = 0.016
        self.lean = 7.0
        self.arm_base = -20.0
        self.arm_swing = 22.0
        self.elbow = 48.0
        self.refresh_speed()


class Gesture(Motion):
    def __init__(self, name, attitude, keys):
        last = keys[-1][0]
        super().__init__(name, last, False)
        self.base = Idle()
        self.keys = [(0, attitude), (1, attitude), *keys[:-1], (last - 1, attitude), (last, attitude)]

    def attitude_at(self, frame):
        frames = [at for at, _ in self.keys]
        blended = {}
        for name in self.keys[0][1].values:
            table = np.array([attitude[name] for _, attitude in self.keys])
            blended[name] = [float(monotone_curve(frames, column, np.array(float(frame)))) for column in table.T]
        return self.keys[0][1].vary(**blended)

    def apply(self, pose, frame):
        self.base.apply(pose, frame)
        self.attitude_at(frame).apply(pose)


class AskQuestion(Gesture):
    def __init__(self, calm):
        offered = calm.vary(right_wrist=(-0.250, -0.335, 1.200), right_elbow=(-0.55, 0.50, -0.80), right_hand=(72, -6, 0), right_curl=(14, 18, 2), head=(-19, 0, 5), chest=(11, 0, 3))
        pressed = offered.vary(right_wrist=(-0.285, -0.385, 1.235), right_hand=(78, -14, 0), right_curl=(6, 10, -4), head=(-22, 4, 9), chest=(14, 0, 6))
        waiting = offered.vary(right_wrist=(-0.270, -0.350, 1.205), head=(-17, -3, 6))
        super().__init__("ask", calm, [(16, offered), (26, pressed), (36, waiting), (48, pressed), (74, waiting), (98, calm)])


class LeaveKnife(Gesture):
    def __init__(self, calm):
        touching = calm.vary(right_wrist=(-0.262, -0.262, 1.245), right_elbow=(-0.90, 0.45, -0.35), right_hand=(-10, 24, 0), right_curl=(34, 40, 14), head=(2, 0, -10), chest=(14, 0, -3))
        opened = calm.vary(right_wrist=(-0.400, -0.310, 1.200), right_elbow=(-0.50, 0.60, -0.70), right_hand=(38, -18, 0), right_curl=(0, 2, -10), head=(-20, 0, 8), chest=(10, 0, -2))
        shaking = opened.vary(head=(-20, 0, -9))
        super().__init__("leave_knife", calm, [(16, touching), (28, touching), (42, opened), (50, shaking), (58, opened), (70, opened), (92, calm)])


class OfferWrists(Gesture):
    def __init__(self, calm):
        offered = calm.vary(
            left_wrist=(0.150, -0.345, 1.190), left_elbow=(0.55, 0.50, -0.80), left_hand=(45, 2, 0), left_curl=(40, 48, 12),
            right_wrist=(-0.150, -0.345, 1.190), right_elbow=(-0.55, 0.50, -0.80), right_hand=(45, 2, 0), right_curl=(40, 48, 12),
            head=(-4, 0, 0), chest=(15, 0, 0),
        )
        looking = offered.vary(head=(-21, 0, 0))
        super().__init__("offer_wrists", calm, [(22, offered), (40, offered), (52, looking), (86, looking), (112, calm)])


class GiveThanks(Gesture):
    def __init__(self, calm):
        hand_on_heart = calm.vary(right_wrist=(-0.175, -0.240, 1.345), right_elbow=(-0.80, 0.00, -0.75), right_hand=(0, 30, 0), right_curl=(14, 18, 4))
        bowed = hand_on_heart.vary(spine=(11, 0, 0), chest=(18, 0, 0), neck=(10, 0, 0), head=(0, 0, 0))
        super().__init__("thank", calm, [(16, hand_on_heart), (32, bowed), (46, bowed), (62, hand_on_heart), (86, calm)])


def stooped_motions():
    calm = Attitude()
    return [Standing(calm), StoopedWalk(calm), StoopedHurry(calm), AskQuestion(calm), LeaveKnife(calm), OfferWrists(calm), GiveThanks(calm)]
