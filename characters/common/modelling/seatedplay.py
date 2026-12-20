from mathutils import Vector

from common.modelling.crowdplay import FolkAttitude
from common.modelling.gestures import Gesture, Standing
from common.modelling.motions import TravellingMotion


class SeatedAttitude(FolkAttitude):
    def extra_values(self):
        return super().extra_values() | {
            "root": (0.0, 0.0, 0.0), "spine": (9, 0, 0), "chest": (12, 0, 0), "neck": (4, 0, 0), "head": (-20, 0, 0), "hips": (6, 0, 0),
            "left_wrist": (0.125, -0.375, 0.690), "left_elbow": (0.80, 0.50, -0.30), "left_hand": (20, 12, 0), "left_curl": (26, 32, 10),
            "right_wrist": (-0.115, -0.395, 0.700), "right_elbow": (-0.80, 0.50, -0.30), "right_hand": (20, 12, 0), "right_curl": (30, 36, 12),
            "left_ankle": (0.170, -0.400, 0.090), "right_ankle": (-0.180, -0.330, 0.090), "seat": (0.0, 0.0, 0.365),
        }

    def from_root(self, name):
        return Vector(self[name]) - Vector(self["root"])

    def place_hand(self, pose, label):
        side = "left" if label == "L" else "right"
        pose.place_wrist(label, self.from_root(f"{side}_wrist"), self[f"{side}_elbow"], *self[f"{side}_hand"])
        pose.curl(label, *self[f"{side}_curl"])

    def apply(self, pose):
        _, back, drop = self["seat"]
        pose.rotate("hips", *self["hips"], shift=(0, back - self["root"][1], -drop))
        self.bend_body(pose)
        for label, side, sign in (("L", "left", 1), ("R", "right", -1)):
            self.place_hand(pose, label)
            pose.place_foot(label, self.from_root(f"{side}_ankle"), 0.0, Vector((sign * 0.25, -0.70, 0.70)), yaw=sign * 12)
        pose.solve()


class Sit(Standing):
    def __init__(self, attitude):
        super().__init__(attitude)
        self.name = "sit"


class TalkSeated(Gesture):
    def __init__(self, calm):
        opened = calm.vary(right_wrist=(-0.270, -0.470, 0.940), right_elbow=(-0.70, 0.40, -0.60), right_hand=(60, -8, 0), right_curl=(12, 16, 2), spine=(6, 0, 0), chest=(8, 0, 3), head=(-16, 0, 5))
        pressed = opened.vary(right_wrist=(-0.290, -0.500, 0.985), right_hand=(70, -12, 0), head=(-18, 3, 8))
        super().__init__("sit_talk", calm, [(16, opened), (28, pressed), (42, opened), (54, pressed), (72, opened), (96, calm)])


class StandUp(TravellingMotion):
    def __init__(self, calm):
        super().__init__("stand_up", 54, False, (0.0, -0.365), (10, 44))
        leaning = calm.vary(seat=(0, -0.060, 0.340), hips=(26, 0, 0), spine=(12, 0, 0), chest=(14, 0, 0), head=(-26, 0, 0), left_wrist=(0.170, -0.400, 0.640), right_wrist=(-0.170, -0.390, 0.640))
        rising = leaning.vary(seat=(0, -0.270, 0.180), hips=(24, 0, 0), left_wrist=(0.230, -0.420, 0.700), right_wrist=(-0.230, -0.410, 0.700))
        upright = calm.vary(
            seat=(0, -0.365, 0.012), hips=(0, 0, 0), spine=(0, 0, 0), chest=(0, 0, 0), neck=(0, 0, 0), head=(0, 0, 0),
            left_wrist=(0.330, -0.420, 0.975), right_wrist=(-0.330, -0.420, 0.975), left_elbow=(0.30, 1.00, 0.00), right_elbow=(-0.30, 1.00, 0.00), left_hand=(0, 0, 0), right_hand=(0, 0, 0), left_curl=(10, 14, 4), right_curl=(10, 14, 4),
        )
        self.rise = Gesture("rise", calm, [(14, leaning), (28, rising), (44, upright), (54, upright)])
        self.rise.keys = [(0, calm), (14, leaning), (28, rising), (44, upright), (54, upright)]

    def apply(self, pose, frame):
        self.rise.attitude_at(frame).vary(root=(*self.root_offset(frame), 0.0)).apply(pose)


def seated_motions():
    calm = SeatedAttitude()
    return [Sit(calm), TalkSeated(calm), StandUp(calm)]
