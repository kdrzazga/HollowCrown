import math

from common.modelling.crowdplay import Beg, Cower, FolkAttitude, FolkRun, FolkWalk, Talk
from common.modelling.gestures import Gesture, Standing
from common.modelling.motions import Motion

VAT_LIFT = 0.300


class FloatingAttitude(FolkAttitude):
    def extra_values(self):
        return super().extra_values() | {"lift": (0, 0, 0), "left_leg": (0, 0, 0), "right_leg": (0, 0, 0)}

    def apply(self, pose):
        lift, *_ = self["lift"]
        if lift > 1e-5:
            pose.rotate("hips", shift=(0, 0, lift))
            for label, side in (("L", "left_leg"), ("R", "right_leg")):
                for bone, pitch in zip(("thigh", "shin", "foot"), self[side]):
                    pose.rotate(f"{bone}.{label}", pitch=pitch)
            pose.solve()
        super().apply(pose)


def standing_attitude():
    return FloatingAttitude(left_wrist=(0.355, -0.060, 0.985), left_elbow=(0.35, 1.00, 0.00), left_hand=(4, 4, 0), left_curl=(18, 24, 6), chest=(5, 0, 0), head=(0, 0, 0))


def floating_attitude(calm):
    return calm.vary(
        lift=(VAT_LIFT, 0, 0), left_leg=(-13, 25, 36), right_leg=(-6, 17, 40), spine=(3, 0, 0), chest=(5, 0, 0), neck=(7, 0, 0), head=(16, 4, 0),
        left_wrist=(0.300, -0.235, 1.165), left_elbow=(0.85, 0.50, -0.20), left_hand=(26, 8, 0), left_curl=(26, 32, 10),
        right_wrist=(-0.320, -0.200, 1.120), right_elbow=(-0.85, 0.50, -0.20), right_hand=(26, 8, 0), right_curl=(26, 32, 10),
    )


class Floating(Motion):
    def __init__(self, attitude):
        super().__init__("float", 150, True)
        self.attitude = attitude

    def apply(self, pose, frame):
        turn = 2 * math.pi * frame / self.frames
        drift, sway = math.sin(turn), math.sin(turn - 1.1)
        left, right, head = (self.attitude[name] for name in ("left_wrist", "right_wrist", "head"))
        self.attitude.vary(
            lift=(VAT_LIFT + 0.018 * drift, 0, 0), head=(head[0] + 2.5 * sway, head[1], 2.0 * drift),
            left_wrist=(left[0] + 0.012 * sway, left[1], left[2] + 0.016 * sway), right_wrist=(right[0] - 0.012 * drift, right[1], right[2] + 0.014 * drift),
            left_leg=(-13 + 2.5 * sway, 25 - 2 * drift, 36), right_leg=(-6 - 2.5 * sway, 17 + 2 * drift, 40),
        ).apply(pose)


class BreakFree(Gesture):
    def __init__(self, calm, floating):
        waking = floating.vary(head=(-10, 0, 0), chest=(-2, 0, 0), left_wrist=(0.250, -0.340, 1.350), right_wrist=(-0.250, -0.340, 1.350), left_hand=(-60, 0, 0), right_hand=(-60, 0, 0), left_curl=(4, 6, 0), right_curl=(4, 6, 0))
        landed = waking.vary(lift=(0, 0, 0), left_leg=(0, 0, 0), right_leg=(0, 0, 0), head=(6, 0, 0), left_wrist=(0.300, -0.300, 1.160), right_wrist=(-0.300, -0.300, 1.160), left_hand=(0, 0, 0), right_hand=(0, 0, 0))
        collapsed = landed.vary(crouch=(0.330, 0.140, 18.0), spine=(16, 0, 0), chest=(16, 0, 0), neck=(8, 0, 0), head=(12, 0, 0), left_wrist=(0.215, -0.350, 1.020), right_wrist=(-0.215, -0.350, 1.020), left_hand=(0, 10, 0), right_hand=(0, 10, 0), left_curl=(30, 36, 10), right_curl=(30, 36, 10))
        gasping = collapsed.vary(crouch=(0.310, 0.130, 16.0), chest=(10, 0, 0), head=(-10, 0, 0))
        rising = calm.vary(crouch=(0.110, 0.070, 6.0), spine=(9, 0, 0), chest=(12, 0, 0), head=(4, 0, 6), left_wrist=(0.330, -0.200, 1.030), right_wrist=(-0.330, -0.200, 1.030))
        super().__init__("break_free", calm, [(12, waking), (24, waking), (34, landed), (48, collapsed), (62, gasping), (74, collapsed), (88, gasping), (110, rising), (138, calm)])
        self.keys[:2] = [(0, floating), (1, floating)]


class LookAtHands(Gesture):
    def __init__(self, calm):
        raised = calm.vary(
            left_wrist=(0.140, -0.300, 1.270), left_elbow=(0.60, 0.50, -0.80), left_hand=(80, 4, 0), left_curl=(16, 20, 0),
            right_wrist=(-0.140, -0.300, 1.270), right_elbow=(-0.60, 0.50, -0.80), right_hand=(80, 4, 0), right_curl=(16, 20, 0), chest=(8, 0, 0), neck=(8, 0, 0), head=(18, 0, 8),
        )
        turned = raised.vary(left_hand=(10, 10, 0), right_hand=(10, 10, 0), head=(18, 0, -8))
        clenched = raised.vary(left_curl=(62, 72, 28), right_curl=(62, 72, 28), head=(20, 0, 0))
        super().__init__("look_at_hands", calm, [(22, raised), (38, raised), (52, turned), (66, turned), (78, raised), (88, clenched), (100, clenched), (122, calm)])


class SeeOwnFace(Gesture):
    def __init__(self, calm):
        staring = calm.vary(head=(-4, 8, 0), chest=(7, 0, 0))
        reaching = staring.vary(left_wrist=(0.130, -0.470, 1.440), left_elbow=(0.60, 0.30, -0.80), left_hand=(-30, 0, 0), left_curl=(10, 14, 2))
        comparing = reaching.vary(right_wrist=(-0.150, -0.185, 1.560), right_elbow=(-0.80, 0.00, -0.90), right_hand=(-24, 12, 0), right_curl=(14, 18, 4), head=(0, -5, 0))
        recoiling = staring.vary(chest=(-3, 0, 0), head=(4, 0, 10))
        super().__init__("see_own_face", calm, [(14, staring), (34, reaching), (54, comparing), (80, comparing), (96, recoiling), (118, calm)])


def vat_motions():
    calm = standing_attitude()
    floating = floating_attitude(calm)
    gaits = [FolkWalk(calm, "", 0.80), FolkRun(0.90, 0.80)]
    return [Standing(calm), *gaits, Floating(floating), BreakFree(calm, floating), LookAtHands(calm), SeeOwnFace(calm), Talk(calm), Beg(calm), Cower(calm)]
