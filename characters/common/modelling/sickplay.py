from common.modelling.crowdplay import Beg, Cough, Cower, FolkAttitude, FolkWalk, Talk
from common.modelling.gestures import Gesture, Standing
from common.modelling.vatplay import LookAtHands


def sick_attitude():
    return FolkAttitude(
        spine=(7, 0, 0), chest=(10, 4, 0), neck=(4, 0, 0), head=(-14, 4, 0),
        left_wrist=(0.130, -0.235, 1.225), left_elbow=(0.85, 0.40, -0.50), left_hand=(0, 30, 0), left_curl=(52, 60, 24),
        right_wrist=(-0.330, -0.130, 0.995), right_curl=(22, 28, 8),
    )


class DraggingWalk(FolkWalk):
    def __init__(self, attitude):
        super().__init__(attitude, "L", 0.56)
        self.frames = 40
        self.stance = 0.66
        self.lift = 0.045
        self.lean = 2.0
        self.hip_roll = 6.0
        self.sway = 0.030
        self.arm_swing = 9.0
        self.dragged_lift = 0.30
        self.refresh_speed()

    def foot(self, phase, rest):
        y, z, pitch = super().foot(phase, rest)
        if rest.x > 0:
            return y, rest.z + (z - rest.z) * self.dragged_lift, pitch * self.dragged_lift
        return y, z, pitch

    def apply(self, pose, frame):
        super().apply(pose, frame)
        self.attitude.bend_body(pose)
        self.attitude.place_hand(pose, "L")
        pose.solve()


class DraggingHurry(DraggingWalk):
    def __init__(self, attitude):
        super().__init__(attitude)
        self.name, self.frames = "run", 26
        self.step_front *= 1.30
        self.step_back *= 1.30
        self.lift = 0.070
        self.arm_swing = 18.0
        self.elbow = 34.0
        self.refresh_speed()


class Petrify(Gesture):
    def __init__(self, calm):
        seized = calm.vary(spine=(2, 0, 0), chest=(2, 0, 0), head=(-16, 8, 0), right_wrist=(-0.300, -0.200, 1.150), right_hand=(20, 0, 0), right_curl=(40, 50, 20), crouch=(0.030, 0.010, 0.0))
        reaching = seized.vary(right_wrist=(-0.235, -0.420, 1.540), right_elbow=(-0.60, 0.30, -0.80), right_hand=(40, -8, 0), right_curl=(16, 24, 2), head=(-28, 6, 6), chest=(-2, 4, 6))
        rigid = reaching.vary(right_wrist=(-0.225, -0.435, 1.575), head=(-32, 8, 8))
        super().__init__("petrify", calm, [(18, seized), (48, reaching), (70, rigid), (118, rigid), (150, calm)])
        self.events = {"stone": 94}


def sick_motions():
    calm = sick_attitude()
    return [Standing(calm), DraggingWalk(calm), DraggingHurry(calm), Talk(calm), Cough(calm), Beg(calm), LookAtHands(calm), Petrify(calm), Cower(calm)]
