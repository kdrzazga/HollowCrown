import math

from mathutils import Vector

from common.modelling.gestures import Attitude, Gesture, Standing
from common.modelling.motions import Run, Walk


class FolkAttitude(Attitude):
    def extra_values(self):
        return {
            "spine": (0, 0, 0), "chest": (3, 0, 0), "neck": (2, 0, 0), "head": (-4, 0, 0),
            "left_wrist": (0.290, -0.085, 1.075), "left_elbow": (0.75, 0.80, -0.10), "left_hand": (10, 12, 0), "left_curl": (34, 40, 12),
            "right_wrist": (-0.350, -0.050, 0.985), "right_elbow": (-0.35, 1.00, 0.00), "right_hand": (4, 4, 0), "right_curl": (16, 22, 6),
            "crouch": (0.0, 0.0, 0.0),
        }

    def apply(self, pose):
        super().apply(pose)
        drop, back, pitch = self["crouch"]
        if abs(drop) + abs(back) + abs(pitch) < 1e-5:
            return
        pose.rotate("hips", pitch=pitch, shift=(0, back, -drop))
        pose.solve()
        for label in "LR":
            self.place_hand(pose, label)
            ankle = pose.heads[f"foot.{label}"]
            pose.place_foot(label, Vector(ankle), 0.0, Vector((0, -1, 0)))
        pose.solve()


class FolkWalk(Walk):
    def __init__(self, attitude, held_hands, stride):
        super().__init__()
        self.attitude = attitude
        self.held_hands = held_hands
        self.frames = 31
        self.step_front *= stride
        self.step_back *= stride
        self.arm_swing = 19.0
        self.elbow = 18.0
        self.lean = 2.0
        self.refresh_speed()

    def apply(self, pose, frame):
        super().apply(pose, frame)
        for label in self.held_hands:
            self.attitude.place_hand(pose, label)
        pose.solve()


class FolkRun(Run):
    def __init__(self, stride, knee_lift):
        super().__init__()
        self.frames = 20
        self.step_front *= stride
        self.step_back *= stride
        self.lift *= knee_lift
        self.arm_swing = 30.0
        self.arm_spread = 16.0
        self.elbow = 66.0
        self.pelvis_drop = 0.036
        self.bob = 0.026
        self.lean = 11.0
        self.refresh_speed()


class Talk(Gesture):
    def __init__(self, calm):
        opened = calm.vary(right_wrist=(-0.270, -0.310, 1.220), right_elbow=(-0.60, 0.55, -0.80), right_hand=(60, -8, 0), right_curl=(12, 16, 0), head=(-5, 3, 5), chest=(4, 0, 3))
        pressed = opened.vary(right_wrist=(-0.225, -0.360, 1.235), right_hand=(66, 4, 0), right_curl=(22, 26, 6), head=(0, -3, 3))
        both = opened.vary(left_wrist=(0.285, -0.310, 1.215), left_elbow=(0.60, 0.55, -0.80), left_hand=(60, -8, 0), left_curl=(12, 16, 0), head=(-7, 5, -5), chest=(2, 0, -3))
        wider = both.vary(left_wrist=(0.330, -0.300, 1.240), right_wrist=(-0.330, -0.300, 1.240), left_hand=(70, -14, 0), right_hand=(70, -14, 0), head=(-5, 8, -2))
        nodding = opened.vary(head=(6, 0, 2))
        super().__init__("talk", calm, [(14, opened), (22, pressed), (30, opened), (38, pressed), (52, both), (64, wider), (76, wider), (90, opened), (97, nodding), (104, opened), (122, calm)])


class GiveDirections(Gesture):
    def __init__(self, calm):
        turned = calm.vary(head=(-4, 0, -34), neck=(2, 0, -10), chest=(3, 0, -12))
        raised = turned.vary(right_wrist=(-0.480, -0.330, 1.440), right_elbow=(-0.60, 0.60, -0.70), right_hand=(0, 0, 0), right_curl=(10, 8, 24))
        farther = raised.vary(right_wrist=(-0.510, -0.355, 1.480), head=(-6, 0, -38))
        explaining = raised.vary(head=(-3, 4, 12), neck=(2, 0, 2))
        super().__init__("give_directions", calm, [(10, turned), (22, raised), (32, farther), (40, raised), (48, farther), (62, explaining), (76, explaining), (98, calm)])


class Cough(Gesture):
    def __init__(self, calm):
        covered = calm.vary(
            right_wrist=(-0.092, -0.185, 1.560), right_elbow=(-0.60, 0.00, -1.00), right_hand=(0, 24, 0), right_curl=(64, 74, 30),
            left_wrist=(0.110, -0.205, 1.255), left_elbow=(0.85, 0.50, -0.50), left_hand=(0, 28, 0), left_curl=(20, 26, 8), spine=(6, 0, 0), chest=(10, 0, 0), neck=(6, 0, 0), head=(10, 0, 0),
        )
        bent = covered.vary(spine=(14, 0, 0), chest=(20, 0, 0), neck=(10, 0, 0), head=(16, 0, 0), crouch=(0.020, 0.020, 0.0))
        looking = calm.vary(right_wrist=(-0.140, -0.330, 1.330), right_elbow=(-0.70, 0.40, -0.80), right_hand=(50, 10, 0), right_curl=(20, 24, 4), spine=(3, 0, 0), chest=(7, 0, 0), head=(14, 0, 4))
        super().__init__("cough", calm, [(13, covered), (18, bent), (23, covered), (28, bent), (33, covered), (44, covered), (49, bent), (56, covered), (72, looking), (92, looking), (114, calm)])


class Beg(Gesture):
    def __init__(self, calm):
        held_out = calm.vary(
            left_wrist=(0.105, -0.350, 1.190), left_elbow=(0.60, 0.50, -0.80), left_hand=(84, 4, 0), left_curl=(18, 22, 0),
            right_wrist=(-0.105, -0.350, 1.190), right_elbow=(-0.60, 0.50, -0.80), right_hand=(84, 4, 0), right_curl=(18, 22, 0),
            spine=(9, 0, 0), chest=(12, 0, 0), neck=(4, 0, 0), head=(-24, 0, 0), crouch=(0.060, 0.040, 3.0),
        )
        pleading = held_out.vary(left_wrist=(0.120, -0.420, 1.235), right_wrist=(-0.120, -0.420, 1.235), head=(-28, 5, 0), crouch=(0.100, 0.060, 5.0))
        despairing = held_out.vary(head=(8, 0, 0), left_wrist=(0.120, -0.300, 1.150), right_wrist=(-0.120, -0.300, 1.150))
        super().__init__("beg", calm, [(20, held_out), (32, pleading), (42, held_out), (54, pleading), (70, pleading), (88, despairing), (102, despairing), (126, calm)])


class Cower(Gesture):
    def __init__(self, calm):
        startled = calm.vary(
            left_wrist=(0.200, -0.300, 1.420), left_elbow=(0.80, 0.20, -0.75), left_hand=(-30, -10, 0), left_curl=(4, 6, -6),
            right_wrist=(-0.200, -0.300, 1.420), right_elbow=(-0.80, 0.20, -0.75), right_hand=(-30, -10, 0), right_curl=(4, 6, -6),
            spine=(-3, 0, 0), chest=(-3, 0, 0), head=(-6, 0, 0), crouch=(0.030, 0.030, 0.0),
        )
        shielded = startled.vary(
            left_wrist=(0.085, -0.245, 1.790), right_wrist=(-0.095, -0.265, 1.745), left_elbow=(0.90, -0.45, -0.40), right_elbow=(-0.90, -0.45, -0.40), left_hand=(-20, 24, 0), right_hand=(-20, 24, 0),
            left_curl=(26, 32, 8), right_curl=(26, 32, 8), spine=(14, 0, 0), chest=(18, 0, 6), neck=(12, 0, 0), head=(14, 0, 8), crouch=(0.260, 0.130, 12.0),
        )
        trembling = shielded.vary(chest=(20, 0, 4), crouch=(0.272, 0.132, 12.0), head=(16, 0, 5))
        peeking = shielded.vary(left_wrist=(0.190, -0.290, 1.620), right_wrist=(-0.165, -0.300, 1.540), head=(-14, 0, 0), crouch=(0.220, 0.110, 10.0))
        shakes = [(frame, trembling if index % 2 else shielded) for index, frame in enumerate(range(20, 61, 5))]
        super().__init__("cower", calm, [(9, startled), *shakes, (76, peeking), (92, peeking), (120, calm)])


class WalkingStyle:
    def __init__(self, held_hands, stride, knee_lift):
        self.held_hands = held_hands
        self.stride = stride
        self.knee_lift = knee_lift


def crowd_motions(calm, style):
    gaits = [FolkWalk(calm, style.held_hands, style.stride), FolkRun(style.stride, style.knee_lift)]
    return [Standing(calm), *gaits, Talk(calm), GiveDirections(calm), Cough(calm), Beg(calm), Cower(calm)]


def relaxed_attitude():
    return FolkAttitude()


def folded_hands_attitude():
    return FolkAttitude(
        left_wrist=(0.105, -0.205, 1.075), left_elbow=(0.85, 0.60, -0.10), left_hand=(0, 26, 0), left_curl=(26, 30, 8),
        right_wrist=(-0.105, -0.222, 1.062), right_elbow=(-0.85, 0.60, -0.10), right_hand=(0, 26, 0), right_curl=(26, 30, 8),
        head=(-3, 0, 3),
    )
