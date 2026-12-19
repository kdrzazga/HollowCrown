from common.modelling.crowdplay import FolkRun, FolkWalk, Talk, folded_hands_attitude
from common.modelling.gestures import Gesture, Standing


class Bow(Gesture):
    def __init__(self, calm):
        hand_on_heart = calm.vary(right_wrist=(-0.170, -0.255, 1.345), right_elbow=(-0.80, 0.00, -0.75), right_hand=(0, 30, 0), right_curl=(10, 14, 4))
        bowed = hand_on_heart.vary(spine=(10, 0, 0), chest=(16, 0, 0), neck=(8, 0, 0), head=(6, 0, 0), crouch=(0.060, 0.050, 0.0), left_wrist=(0.300, -0.120, 1.060), left_elbow=(0.70, 0.80, -0.10), left_hand=(20, 4, 0))
        super().__init__("bow", calm, [(16, hand_on_heart), (34, bowed), (52, bowed), (72, hand_on_heart), (96, calm)])


class OfferBargain(Gesture):
    def __init__(self, calm):
        shown = calm.vary(right_wrist=(-0.230, -0.300, 1.330), right_elbow=(-0.60, 0.40, -0.80), right_hand=(60, -6, 0), right_curl=(4, 6, 0), head=(0, 0, 4))
        offered = shown.vary(right_wrist=(-0.170, -0.440, 1.210), right_hand=(84, 2, 0), right_curl=(10, 12, 0), chest=(8, 0, 8), head=(-6, 4, -3))
        patient = offered.vary(head=(-4, -5, -4))
        closing = offered.vary(right_wrist=(-0.180, -0.380, 1.235), right_curl=(62, 72, 28), head=(-2, 0, 0))
        super().__init__("offer_bargain", calm, [(16, shown), (34, offered), (58, patient), (72, patient), (84, closing), (94, closing), (116, calm)])


class WeighPrice(Gesture):
    def __init__(self, calm):
        level = calm.vary(
            left_wrist=(0.240, -0.340, 1.200), left_elbow=(0.60, 0.50, -0.80), left_hand=(82, 2, 0), left_curl=(14, 18, 0),
            right_wrist=(-0.240, -0.340, 1.200), right_elbow=(-0.60, 0.50, -0.80), right_hand=(82, 2, 0), right_curl=(14, 18, 0), head=(6, 0, 0),
        )
        right_heavy = level.vary(left_wrist=(0.240, -0.340, 1.270), right_wrist=(-0.240, -0.340, 1.130), head=(8, -3, -12))
        left_heavy = level.vary(left_wrist=(0.240, -0.340, 1.130), right_wrist=(-0.240, -0.340, 1.270), head=(8, 3, 12))
        decided = right_heavy.vary(head=(-6, 4, 0))
        super().__init__("weigh_price", calm, [(18, level), (32, right_heavy), (48, left_heavy), (64, right_heavy), (76, decided), (90, decided), (114, calm)])


class Refuse(Gesture):
    def __init__(self, calm):
        raised = calm.vary(right_wrist=(-0.225, -0.290, 1.440), right_elbow=(-0.50, 0.25, -0.95), right_hand=(-80, -12, 0), right_curl=(2, 4, 0), head=(-6, 0, 7))
        shaking = raised.vary(head=(-6, 0, -9))
        lowered = calm.vary(head=(-8, 0, 0))
        super().__init__("refuse", calm, [(14, raised), (24, shaking), (34, raised), (44, shaking), (56, raised), (74, lowered), (90, calm)])


def envoy_motions():
    calm = folded_hands_attitude()
    gaits = [FolkWalk(calm, "L", 0.80), FolkRun(0.76, 0.55)]
    return [Standing(calm), *gaits, Talk(calm), Bow(calm), OfferBargain(calm), WeighPrice(calm), Refuse(calm)]
