from common.modelling.crowdplay import Cower, FolkRun, FolkWalk, Talk, folded_hands_attitude, relaxed_attitude
from common.modelling.envoyplay import Bow
from common.modelling.gestures import Gesture, Standing
from common.modelling.synodplay import Whisper


class Curtsey(Gesture):
    def __init__(self, calm):
        gathered = calm.vary(
            left_wrist=(0.380, -0.110, 1.000), left_elbow=(0.70, 0.80, -0.10), left_hand=(20, -6, 0), left_curl=(40, 46, 18),
            right_wrist=(-0.380, -0.110, 1.000), right_elbow=(-0.70, 0.80, -0.10), right_hand=(20, -6, 0), right_curl=(40, 46, 18), head=(4, 0, 0),
        )
        lowered = gathered.vary(crouch=(0.150, 0.040, 0.0), chest=(9, 0, 0), neck=(6, 0, 0), head=(10, 0, 5), left_wrist=(0.420, -0.130, 1.080), right_wrist=(-0.420, -0.130, 1.080))
        super().__init__("curtsey", calm, [(16, gathered), (36, lowered), (52, lowered), (70, gathered), (92, calm)])


class Titter(Gesture):
    def __init__(self, calm):
        covered = calm.vary(right_wrist=(-0.105, -0.245, 1.500), right_elbow=(-0.75, 0.05, -0.85), right_hand=(-12, 14, 0), right_curl=(14, 18, 6), head=(2, 0, 8))
        laughing = covered.vary(chest=(8, 0, 2), neck=(5, 0, 0), head=(7, 5, 12))
        shakes = [(frame, laughing if index % 2 else covered) for index, frame in enumerate(range(16, 57, 5))]
        super().__init__("titter", calm, [*shakes, (68, covered), (90, calm)])


class Dance(Gesture):
    def __init__(self, calm):
        ready = calm.vary(
            left_wrist=(0.430, -0.250, 1.420), left_elbow=(0.70, 0.40, -0.60), left_hand=(20, -6, 0), left_curl=(10, 14, 2),
            right_wrist=(-0.300, -0.270, 1.180), right_elbow=(-0.80, 0.50, -0.30), right_hand=(40, 4, 0), right_curl=(16, 20, 4), head=(-5, 0, 16),
        )
        dipped = ready.vary(crouch=(0.070, 0.0, 0.0), spine=(0, 5, 6), chest=(0, 6, 10), head=(-5, -5, 18))
        mirrored = calm.vary(
            left_wrist=(0.300, -0.270, 1.180), left_elbow=(0.80, 0.50, -0.30), left_hand=(40, 4, 0), left_curl=(16, 20, 4),
            right_wrist=(-0.430, -0.250, 1.420), right_elbow=(-0.70, 0.40, -0.60), right_hand=(20, -6, 0), right_curl=(10, 14, 2), head=(-5, 0, -16),
        )
        turned = mirrored.vary(crouch=(0.070, 0.0, 0.0), spine=(0, -5, -6), chest=(0, -6, -10), head=(-5, 5, -18))
        super().__init__("dance", calm, [(16, ready), (28, dipped), (40, ready), (56, mirrored), (68, turned), (80, mirrored), (96, ready), (108, dipped), (120, ready), (140, calm)])


def lord_motions():
    calm = relaxed_attitude()
    gaits = [FolkWalk(calm, "L", 0.92), FolkRun(0.92, 0.90)]
    return [Standing(calm), *gaits, Bow(calm), Talk(calm), Whisper(calm), Titter(calm), Dance(calm), Cower(calm)]


def lady_motions():
    calm = folded_hands_attitude()
    gaits = [FolkWalk(calm, "LR", 0.74), FolkRun(0.74, 0.55)]
    return [Standing(calm), *gaits, Curtsey(calm), Talk(calm), Whisper(calm), Titter(calm), Dance(calm), Cower(calm)]
