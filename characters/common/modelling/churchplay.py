from common.modelling.crowdplay import Cower, FolkRun, FolkWalk, folded_hands_attitude
from common.modelling.gestures import Gesture, Standing
from common.modelling.synodplay import Bless


class Preach(Gesture):
    def __init__(self, calm):
        opened = calm.vary(
            left_wrist=(0.330, -0.310, 1.250), left_elbow=(0.65, 0.50, -0.70), left_hand=(66, -8, 0), left_curl=(10, 14, 0),
            right_wrist=(-0.330, -0.310, 1.250), right_elbow=(-0.65, 0.50, -0.70), right_hand=(66, -8, 0), right_curl=(10, 14, 0), head=(-6, 0, 12),
        )
        warning = opened.vary(right_wrist=(-0.300, -0.300, 1.520), right_hand=(-20, 4, 0), right_curl=(16, 20, 8), head=(-10, 0, -6), chest=(0, 0, 4))
        struck = warning.vary(right_wrist=(-0.270, -0.400, 1.300), head=(4, 0, -10), chest=(7, 0, 6))
        super().__init__("preach", calm, [(18, opened), (34, opened.vary(head=(-6, 0, -14))), (50, warning), (58, struck), (68, warning), (76, struck), (92, opened), (116, calm)])


class Pray(Gesture):
    def __init__(self, calm):
        joined = calm.vary(
            left_wrist=(0.052, -0.265, 1.275), left_elbow=(0.80, 0.30, -0.60), left_hand=(-6, 34, 0), left_curl=(6, 8, 0),
            right_wrist=(-0.052, -0.265, 1.275), right_elbow=(-0.80, 0.30, -0.60), right_hand=(-6, 34, 0), right_curl=(6, 8, 0), head=(10, 0, 0),
        )
        bowed = joined.vary(spine=(6, 0, 0), chest=(9, 0, 0), neck=(8, 0, 0), head=(16, 0, 0))
        super().__init__("pray", calm, [(22, joined), (40, bowed), (84, bowed), (98, joined), (122, calm)])


class GiveMercy(Gesture):
    def __init__(self, calm):
        reaching = calm.vary(right_wrist=(-0.190, -0.205, 1.045), right_elbow=(-0.80, 0.60, -0.20), right_hand=(10, 20, 0), right_curl=(46, 52, 22), head=(10, 0, -8))
        offered = calm.vary(right_wrist=(-0.140, -0.430, 1.230), right_elbow=(-0.60, 0.50, -0.80), right_hand=(80, 2, 0), right_curl=(30, 34, 10), chest=(8, 0, 5), head=(-2, 0, 0))
        withheld = offered.vary(right_wrist=(-0.210, -0.290, 1.290), right_hand=(40, 8, 0), right_curl=(62, 70, 28), chest=(2, 0, 0), head=(-10, 4, 8))
        super().__init__("give_mercy", calm, [(18, reaching), (28, reaching), (46, offered), (70, offered), (82, withheld), (100, withheld), (122, calm)])


def church_motions():
    calm = folded_hands_attitude()
    gaits = [FolkWalk(calm, "LR", 0.70), FolkRun(0.70, 0.50)]
    return [Standing(calm), *gaits, Bless(calm), Preach(calm), Pray(calm), GiveMercy(calm), Cower(calm)]
