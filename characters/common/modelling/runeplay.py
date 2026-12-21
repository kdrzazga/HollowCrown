import math

from mathutils import Vector

from common.modelling.fallplay import Course, Fall, FallPose, Forward
from common.modelling.ground import BodyState, Ground
from common.modelling.motions import Idle, Motion
from common.modelling.skeleton import Pose


class ClutchPose(FallPose):
    def apply(self, pose):
        super().apply(pose)
        pose.place_wrist("R", pose.delta["chest"] @ Vector((-0.070, -0.265, 1.330)), (-0.80, 0.10, -0.70), 0.0, 30.0, 0.0)
        pose.curl("R", 52, 60, 24)
        pose.solve()


def kneeling_pose():
    return ClutchPose(
        hips=(0.0, -0.040, 0.500), hips_turn=(6, 0, 4), spine=(10, 0, 0), chest=(12, 0, 0), neck=(2, 0, 0), head=(-20, 0, 0),
        right_foot=(-0.130, 0.260, 0.12), right_foot_turn=(62, 0, -6), left_foot=(0.140, 0.340, 0.12), left_foot_turn=(62, 0, 8),
        left_wrist=(0.215, -0.350, 0.580), left_elbow=(0.80, 0.50, 0.10), left_hand=(10, 10, 0), left_curl=(26, 32, 10),
    )


class ToKnees(Course):
    def __init__(self):
        super().__init__("forward", (0.0, 0.0), 30)

    def falling(self):
        struck = ClutchPose(
            hips=(0.0, 0.050, 0.925), hips_turn=(-4, 0, 6), spine=(-4, 0, 0), chest=(-8, 0, -6), neck=(-4, 0, 0), head=(-16, 0, 0),
            left_wrist=(0.480, -0.120, 1.060), left_elbow=(0.70, 0.60, -0.20), left_hand=(-20, 0, 0), left_curl=(4, 6, -6),
        )
        bent = struck.vary(
            hips=(0.0, 0.050, 0.860), hips_turn=(10, 0, 4), spine=(14, 0, 0), chest=(20, 0, -4), neck=(10, 0, 0), head=(6, 0, 0),
            right_foot=(-0.130, -0.130, 0.09), left_foot=(0.140, 0.150, 0.11), left_foot_turn=(16, 0, 14), left_wrist=(0.330, -0.320, 0.860), left_hand=(0, 0, 0), left_curl=(26, 32, 10),
        )
        one_knee = bent.vary(
            hips=(0.0, 0.0, 0.610), hips_turn=(8, 0, 4), spine=(12, 0, 0), chest=(16, 0, 0), right_foot=(-0.130, 0.020, 0.10), right_foot_turn=(24, 0, -4),
            left_foot=(0.140, 0.330, 0.12), left_foot_turn=(60, 0, 8), left_wrist=(0.260, -0.360, 0.660),
        )
        return [(5, struck, False), (14, bent, False), (23, one_knee, False)]

    def winded(self):
        slumped = kneeling_pose().vary(chest=(18, 0, 0), head=(4, 0, 0))
        return [(self.lands, slumped, False), (46, kneeling_pose(), False)]


class RuneStruck(Fall):
    def __init__(self):
        course = ToKnees()
        keys = [*course.falling(), *course.winded()]
        super().__init__("rune", Idle(), course, keys, keys[-1][0])


class Kneeling(Motion):
    def __init__(self, name="rune_kneel"):
        super().__init__(name, 90, True)
        self.ground = None

    def apply(self, pose, frame):
        breath = math.sin(frame / self.frames * 4 * math.pi)
        kneeling_pose().vary(spine=(10 + 1.5 * breath, 0, 0), chest=(12 + 2.5 * breath, 0, 0), head=(-20 - 3.0 * breath, 0, 0)).apply(pose)
        if self.ground:
            self.ground.support(pose, BodyState.read(self.ground.skeleton, pose))

    def sample(self, skeleton):
        self.ground = Ground(skeleton.body_shape())
        return super().sample(skeleton)


class FromKnees(Forward):
    def falling(self):
        arched = kneeling_pose().vary(hips=(0.0, -0.030, 0.520), hips_turn=(-2, 0, 4), spine=(-4, 0, 0), chest=(-8, 0, 0), neck=(-6, 0, 0), head=(-16, 0, 0), left_wrist=(0.420, -0.180, 0.760), left_curl=(4, 6, -6))
        pitching = super().falling()[-1][1].vary(sword=None, right_wrist=(-0.360, -0.780, 0.200), right_elbow=(-0.9, 0.2, 0.5))
        return [(7, arched, False), (17, pitching, False)]


class RuneDeath(Fall):
    def __init__(self):
        course = FromKnees()
        keys = [*course.falling(), *course.lifeless()]
        super().__init__("rune_death", Kneeling(), course, keys, keys[-1][0])


class RuneFails(Fall):
    def __init__(self):
        course = ToKnees()
        struck, bent, one_knee = (posture for _, posture, _ in course.falling())
        gasping = one_knee.vary(chest=(10, 0, 0), head=(-14, 0, 0))
        looking = FallPose(
            hips=(0.0, 0.020, 0.965), spine=(3, 0, 0), chest=(6, 0, 0), neck=(8, 0, -4), head=(18, 0, -8),
            right_wrist=(-0.130, -0.370, 1.190), right_elbow=(-0.70, 0.50, -0.60), right_hand=(70, 4, 0), right_curl=(10, 14, 0), left_wrist=(0.330, -0.060, 0.970),
        )
        keys = [(5, struck, False), (14, bent, False), (24, one_knee, False), (46, gasping, False), (62, bent, False), (78, looking, False), (100, looking.vary(head=(14, 0, -4)), False)]
        super().__init__("rune_fails", Idle(), course, keys, 118)
        self.standing_again = 100

    def timeline(self, skeleton):
        return [*super().timeline(skeleton), (self.frames, self.guard_state(skeleton))]


def rune_motions():
    return [RuneStruck(), Kneeling(), RuneDeath()]
