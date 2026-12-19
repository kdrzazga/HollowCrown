from common.modelling.crowdplay import Cower, FolkRun, FolkWalk, folded_hands_attitude
from common.modelling.gestures import Gesture, Standing


class Decree(Gesture):
    def __init__(self, calm):
        raised = calm.vary(right_wrist=(-0.310, -0.270, 1.560), right_elbow=(-0.70, 0.30, -0.70), right_hand=(-80, -10, 0), right_curl=(4, 6, 0), head=(-8, 0, 0), chest=(0, 0, 0))
        held = raised.vary(right_wrist=(-0.300, -0.280, 1.585), head=(-9, 0, -3))
        struck = raised.vary(right_wrist=(-0.270, -0.420, 1.190), right_elbow=(-0.60, 0.50, -0.70), right_hand=(0, 4, 0), right_curl=(6, 8, 4), head=(4, 0, 0), chest=(6, 0, 3))
        super().__init__("decree", calm, [(22, raised), (46, held), (54, struck), (78, struck), (106, calm)])


class SpeakRune(Gesture):
    def __init__(self, calm):
        reaching = calm.vary(right_wrist=(-0.200, -0.440, 1.400), right_elbow=(-0.80, 0.30, -0.60), right_hand=(40, 0, 0), right_curl=(8, 10, 0), head=(-2, 0, 0), chest=(5, 0, 6))
        clawed = reaching.vary(right_wrist=(-0.190, -0.420, 1.410), right_curl=(34, 40, 14), head=(2, 4, 0))
        closed = clawed.vary(right_wrist=(-0.180, -0.350, 1.390), right_hand=(10, 6, 0), right_curl=(66, 76, 30), head=(6, 8, 0))
        super().__init__("speak_rune", calm, [(24, reaching), (44, clawed), (52, closed), (84, closed), (112, calm)])


class Bless(Gesture):
    def __init__(self, calm):
        opened = calm.vary(
            left_wrist=(0.370, -0.300, 1.300), left_elbow=(0.70, 0.50, -0.60), left_hand=(62, -10, 0), left_curl=(8, 10, 0),
            right_wrist=(-0.370, -0.300, 1.300), right_elbow=(-0.70, 0.50, -0.60), right_hand=(62, -10, 0), right_curl=(8, 10, 0), head=(-8, 0, 0),
        )
        lifted = opened.vary(left_wrist=(0.410, -0.260, 1.430), right_wrist=(-0.410, -0.260, 1.430), head=(-12, 0, 0), chest=(0, 0, 0))
        super().__init__("bless", calm, [(22, opened), (44, lifted), (74, lifted), (90, opened), (114, calm)])


class Whisper(Gesture):
    def __init__(self, calm):
        leaning = calm.vary(right_wrist=(-0.165, -0.255, 1.520), right_elbow=(-0.80, 0.10, -0.80), right_hand=(-30, 8, 0), right_curl=(10, 14, 4), chest=(10, 0, 8), neck=(6, 0, 6), head=(6, 0, 14))
        closer = leaning.vary(chest=(13, 0, 9), head=(8, 6, 17))
        super().__init__("whisper", calm, [(20, leaning), (38, closer), (54, leaning), (70, closer), (82, leaning), (106, calm)])


def synod_motions():
    calm = folded_hands_attitude()
    gaits = [FolkWalk(calm, "LR", 0.70), FolkRun(0.70, 0.50)]
    return [Standing(calm), *gaits, Decree(calm), SpeakRune(calm), Bless(calm), Whisper(calm), Cower(calm)]
