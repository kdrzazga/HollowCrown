import math

import numpy as np
from mathutils import Matrix, Vector

from common.modelling.ground import BodyShape, BodyState, Ground
from common.modelling.motions import TravellingMotion, grip_frame
from common.modelling.sculpting import monotone_curve
from common.modelling.skeleton import Pose


class FallPose:
    def __init__(self, **changes):
        self.values = {
            "hips": (0.0, 0.0, 0.98), "hips_turn": (0.0, 0.0, 0.0), "spine": (0.0, 0.0, 0.0), "chest": (0.0, 0.0, 0.0), "neck": (0.0, 0.0, 0.0), "head": (0.0, 0.0, 0.0),
            "left_foot": (0.130, 0.025, 0.09), "left_foot_turn": (0.0, 0.0, 0.0), "left_knee": (0.0, -1.0, 0.0),
            "right_foot": (-0.130, 0.025, 0.09), "right_foot_turn": (0.0, 0.0, 0.0), "right_knee": (0.0, -1.0, 0.0),
            "left_wrist": (0.335, -0.030, 0.965), "left_elbow": (0.3, 1.0, 0.0), "left_hand": (0.0, 0.0, 0.0), "left_curl": (24.0, 30.0, 8.0),
            "right_wrist": (-0.335, -0.030, 0.965), "right_elbow": (-0.3, 1.0, 0.0), "right_hand": (0.0, 0.0, 0.0), "right_curl": (30.0, 36.0, 10.0),
            "sword": None, "blade": (0.0, -0.80, 0.60), "edge": (0.0, -0.60, -0.80),
        }
        unknown = set(changes) - set(self.values)
        if unknown:
            raise ValueError(f"Unknown fall pose fields: {sorted(unknown)}")
        self.values |= changes

    def vary(self, **changes):
        return type(self)(**{**self.values, **changes})

    def __getitem__(self, name):
        return self.values[name]

    def apply(self, pose):
        pitch, roll, yaw = self["hips_turn"]
        pose.rotate("hips", pitch=pitch, roll=roll, yaw=yaw, shift=Vector(self["hips"]) - pose.heads["hips"])
        for bone in ("spine", "chest", "neck", "head"):
            pose.rotate(bone, *self[bone])
        pose.solve()
        for label, side in (("L", "left"), ("R", "right")):
            self.place_foot(pose, label, side)
            if label == "R" and self["sword"]:
                pose.curl("R", 74, 88, 34)
                pose.solve()
                pose.wrap_grip("R", grip_frame(self["sword"], self["blade"], self["edge"]), self["right_elbow"])
            else:
                pose.place_wrist(label, self[f"{side}_wrist"], self[f"{side}_elbow"], *self[f"{side}_hand"])
                pose.curl(label, *self[f"{side}_curl"])
        pose.solve()

    def place_foot(self, pose, label, side):
        pitch, roll, yaw = (math.radians(angle) for angle in self[f"{side}_foot_turn"])
        turn = Matrix.Rotation(yaw, 4, "Z") @ Matrix.Rotation(roll, 4, "Y") @ Matrix.Rotation(pitch, 4, "X")
        end = pose.reach(f"thigh.{label}", f"shin.{label}", f"foot.{label}", Vector(self[f"{side}_foot"]), self[f"{side}_knee"], (0, -1, 0))
        pose.fixed[f"foot.{label}"] = Matrix.Translation(end) @ turn @ Matrix.Translation(-pose.heads[f"foot.{label}"])


class Course:
    def __init__(self, direction, travel, lands):
        self.direction = direction
        self.travel = travel
        self.lands = lands
        self.propped = ()

    def falling(self):
        raise NotImplementedError

    def winded(self):
        raise NotImplementedError

    def lifeless(self):
        raise NotImplementedError

    def rising(self):
        raise NotImplementedError


class Backward(Course):
    def __init__(self):
        super().__init__("back", (0.0, 0.42), 17)

    def falling(self):
        struck = FallPose(
            hips=(0.0, 0.080, 0.900), hips_turn=(-8, 0, 12), spine=(-8, 0, -4), chest=(-12, 0, -8), neck=(10, 0, 0), head=(14, 0, 0),
            right_foot=(-0.110, -0.170, 0.10), right_foot_turn=(-6, 0, -4), left_foot=(0.140, 0.280, 0.13), left_foot_turn=(26, 0, 26), left_knee=(0.3, -1, 0),
            left_wrist=(0.420, -0.300, 1.300), left_elbow=(0.8, 0.5, -0.5), sword=(-0.330, -0.380, 1.300), blade=(-0.10, -0.40, 0.90), edge=(0, -0.90, -0.40), right_elbow=(-0.8, 0.4, -0.5),
        )
        toppling = struck.vary(
            hips=(0.0, 0.320, 0.620), hips_turn=(-34, 0, 6), spine=(0, 0, 0), chest=(4, 0, 0), neck=(16, 0, 0), head=(18, 0, 0),
            right_foot=(-0.130, -0.330, 0.270), right_foot_turn=(-34, 0, -8), right_knee=(-0.15, -0.5, 1), left_foot=(0.150, 0.020, 0.10), left_foot_turn=(-6, 0, 16), left_knee=(0.2, -1, 0.5),
            left_wrist=(0.560, 0.200, 1.050), left_elbow=(0.6, 0.5, -0.8), sword=(-0.540, 0.060, 1.130), blade=(-0.20, -0.10, 0.95), edge=(-0.50, -0.80, -0.20), right_elbow=(-0.5, 0.5, -0.8),
        )
        landing = toppling.vary(
            hips=(0.0, 0.440, 0.180), hips_turn=(-58, 0, 2), spine=(8, 0, 0), chest=(12, 0, 0), neck=(20, 0, 0), head=(16, 0, 0),
            right_foot=(-0.170, -0.310, 0.420), right_foot_turn=(-62, 0, -10), right_knee=(-0.2, 0.1, 1), left_foot=(0.170, -0.260, 0.240), left_foot_turn=(-44, 0, 12), left_knee=(0.2, 0.0, 1),
            left_wrist=(0.600, 0.620, 0.260), left_elbow=(0.4, 0.2, -1), sword=(-0.640, 0.560, 0.420), blade=(-0.30, 0.50, 0.80), edge=(-0.85, 0.10, -0.40), right_elbow=(-0.4, 0.2, -1),
        )
        return [(4, struck, False), (10, toppling, False), (14, landing, False)]

    def flat(self):
        return FallPose(
            hips=(0.0, 0.480, 0.130), hips_turn=(-89, 0, 0), spine=(0, 0, 0), chest=(-1, 0, 0), neck=(2, 0, 0), head=(0, 0, 0),
            right_foot=(-0.200, -0.345, 0.07), right_foot_turn=(-66, -28, 0), right_knee=(-0.5, 0, 1), left_foot=(0.170, -0.320, 0.07), left_foot_turn=(-70, 24, 0), left_knee=(0.4, 0, 1),
            left_wrist=(0.600, 0.740, 0.05), left_elbow=(0.2, -0.6, -0.5), left_hand=(-60, 0, 0), right_wrist=(-0.620, 0.780, 0.05), right_elbow=(-0.2, -0.6, -0.5), right_hand=(-60, 0, 0),
        )

    def winded(self):
        flat = self.flat().vary(sword=(-0.670, 0.790, 0.07), blade=(-0.25, 0.97, 0.0), edge=(-0.97, -0.25, 0.0))
        bounced = flat.vary(neck=(12, 0, 0), head=(10, 0, 0), left_foot=(0.170, -0.290, 0.150), right_foot=(-0.200, -0.300, 0.190), right_knee=(-0.3, 0, 1))
        stirring = flat.vary(head=(6, 0, -14), left_foot=(0.190, -0.130, 0.09), left_foot_turn=(-22, 6, 6), left_knee=(0.3, -0.2, 1), left_wrist=(0.480, 0.720, 0.05), left_elbow=(0.2, -0.3, 1))
        return [(self.lands, bounced, False), (23, flat, True), (34, stirring, True)]

    def lifeless(self):
        bounced = self.flat().vary(neck=(10, 0, 0), head=(8, 0, 10), left_foot=(0.170, -0.290, 0.150), right_foot=(-0.200, -0.290, 0.200), right_knee=(-0.3, 0, 1))
        limp = self.flat().vary(
            neck=(0, 0, 14), head=(-4, 0, 34), left_wrist=(0.560, 0.880, 0.05), left_hand=(-74, 0, 0), right_wrist=(-0.590, 0.600, 0.05), right_hand=(-64, 0, 0),
            right_foot=(-0.270, -0.250, 0.08), right_foot_turn=(-58, -46, -10), right_knee=(-1, 0, 0.5), left_foot_turn=(-64, 38, 0),
        )
        return [(self.lands, bounced, False), (24, limp.vary(head=(-2, 0, 18)), True), (38, limp, True)]

    def rising(self):
        sitting = FallPose(
            hips=(0.0, 0.480, 0.150), hips_turn=(-26, 0, -4), spine=(16, 0, -4), chest=(18, 0, -4), neck=(6, 0, 4), head=(4, 0, 4),
            right_foot=(-0.140, 0.080, 0.10), right_foot_turn=(-4, 0, -6), right_knee=(-0.1, -0.5, 1), left_foot=(0.200, -0.060, 0.10), left_foot_turn=(-12, 0, 14), left_knee=(0.3, -0.3, 1),
            left_wrist=(0.370, 0.760, 0.10), left_elbow=(0.5, 0.8, 0.3), left_hand=(20, 0, -50), left_curl=(6, 8, 4),
            sword=(-0.340, 0.080, 0.500), blade=(0.0, -0.75, 0.66), edge=(0, -0.66, -0.75), right_elbow=(-0.7, 0.6, -0.4),
        )
        swivelling = sitting.vary(
            hips=(0.040, 0.460, 0.330), hips_turn=(14, 8, -8), spine=(14, 4, -4), chest=(12, 4, -2), neck=(-6, 0, 4), head=(-8, 0, 6),
            right_foot=(-0.120, 0.200, 0.09), right_foot_turn=(0, 0, -6), right_knee=(-0.2, -1, 0.6), left_foot=(0.300, 0.560, 0.10), left_foot_turn=(30, 0, 60), left_knee=(0.7, -0.8, 0.1),
            left_wrist=(0.420, 0.400, 0.10), left_elbow=(0.8, 0.5, 0.3), sword=(-0.330, -0.060, 0.720),
        )
        kneeling = swivelling.vary(
            hips=(0.020, 0.430, 0.530), hips_turn=(12, 2, 4), spine=(8, 0, 0), chest=(8, 0, 0), neck=(-6, 0, 0), head=(-10, 0, 0),
            right_foot=(-0.105, 0.215, 0.09), right_foot_turn=(0, 0, -4), left_foot=(0.170, 0.780, 0.12), left_foot_turn=(58, 0, 14), left_knee=(0.2, -1, -0.4),
            left_wrist=(0.330, 0.080, 0.680), left_elbow=(0.8, 0.5, -0.2), left_hand=(0, 0, 0), left_curl=(26, 32, 10), sword=(-0.260, -0.060, 0.920),
        )
        return [(46, sitting, False), (54, swivelling, False), (62, kneeling, False)], 78


class Forward(Course):
    def __init__(self):
        super().__init__("forward", (0.0, -0.42), 22)

    def falling(self):
        buckling = FallPose(
            hips=(0.0, -0.030, 0.800), hips_turn=(-4, 0, 10), spine=(4, 0, -4), chest=(6, 0, -6), neck=(10, 0, 0), head=(12, 0, 0),
            right_foot=(-0.110, -0.140, 0.11), right_foot_turn=(14, 0, -4), left_foot=(0.140, 0.270, 0.13), left_foot_turn=(34, 0, 20),
            left_wrist=(0.360, -0.180, 0.900), left_elbow=(0.6, 0.8, 0), sword=(-0.300, -0.360, 0.980), blade=(0.10, -0.85, 0.40), edge=(0, -0.45, -0.90), right_elbow=(-0.6, 0.7, -0.3),
        )
        kneeling = buckling.vary(
            hips=(0.0, -0.060, 0.515), hips_turn=(8, 0, 4), spine=(10, 0, 0), chest=(12, 0, 0), neck=(14, 0, 0), head=(10, 0, 0),
            right_foot=(-0.130, 0.240, 0.12), right_foot_turn=(62, 0, -6), left_foot=(0.140, 0.330, 0.12), left_foot_turn=(62, 0, 8),
            left_wrist=(0.340, -0.400, 0.640), sword=(-0.340, -0.500, 0.680), blade=(0.30, -0.90, 0.20), edge=(0, -0.20, -0.95),
        )
        pitching = kneeling.vary(
            hips=(0.0, -0.260, 0.400), hips_turn=(52, 0, 2), spine=(8, 0, 0), chest=(4, 0, 0), neck=(-14, 0, 0), head=(-18, 0, 0),
            right_foot=(-0.130, 0.300, 0.12), right_foot_turn=(84, 0, -6), right_knee=(0, -0.7, -0.8), left_foot=(0.140, 0.340, 0.12), left_foot_turn=(84, 0, 8), left_knee=(0, -0.7, -0.8),
            left_wrist=(0.330, -0.900, 0.160), left_elbow=(0.9, 0.2, 0.5), left_hand=(40, 0, -60), left_curl=(8, 10, 4), sword=(-0.420, -0.960, 0.200), blade=(0.55, -0.83, 0.05), edge=(-0.30, -0.90, 0), right_elbow=(-0.9, 0.2, 0.5),
        )
        return [(5, buckling, False), (11, kneeling, False), (18, pitching, False)]

    def flat(self):
        return FallPose(
            hips=(0.0, -0.480, 0.130), hips_turn=(89, 0, 0), spine=(0, 0, 0), chest=(0, 0, 0), neck=(-4, 0, -24), head=(-4, 0, -46),
            right_foot=(-0.180, 0.350, 0.09), right_foot_turn=(148, 0, 14), right_knee=(-0.4, 0, -1), left_foot=(0.170, 0.360, 0.09), left_foot_turn=(150, 0, -12), left_knee=(0.4, 0, -1),
            left_wrist=(0.440, -1.060, 0.05), left_elbow=(1, 0.5, 0.2), left_hand=(80, 0, 0), right_wrist=(-0.440, -1.060, 0.05), right_elbow=(-1, 0.5, 0.2), right_hand=(80, 0, 0),
        )

    def winded(self):
        flat = self.flat().vary(sword=(-0.470, -1.170, 0.07), blade=(0.45, -0.89, 0.0), edge=(-0.89, -0.45, 0.0))
        bounced = flat.vary(neck=(-12, 0, -8), head=(-14, 0, -16), right_foot=(-0.160, 0.320, 0.200), left_foot=(0.150, 0.330, 0.170))
        stirring = flat.vary(neck=(-8, 0, -14), head=(-10, 0, -24), left_wrist=(0.370, -0.880, 0.05))
        return [(self.lands, bounced, False), (28, flat, True), (38, stirring, True)]

    def lifeless(self):
        limp = self.flat().vary(
            right_wrist=(-0.480, -0.560, 0.05), right_elbow=(-1, -0.3, 0.2), right_hand=(20, 0, 0), left_wrist=(0.380, -1.230, 0.05), left_hand=(86, 0, 0),
            left_foot=(0.300, 0.260, 0.09), left_foot_turn=(144, 0, -44), left_knee=(1, 0, -0.3), right_foot_turn=(150, 0, 24),
        )
        bounced = limp.vary(neck=(-6, 0, -12), head=(-6, 0, -24), right_wrist=(-0.470, -0.700, 0.12), right_foot=(-0.170, 0.320, 0.190), left_foot=(0.180, 0.330, 0.160), left_foot_turn=(140, 0, -10), left_knee=(0.4, 0, -1))
        return [(self.lands, bounced, False), (29, limp.vary(head=(-4, 0, -38)), True), (42, limp, True)]

    def rising(self):
        pushing = FallPose(
            hips=(0.0, -0.420, 0.360), hips_turn=(64, 0, 0), spine=(-4, 0, 0), chest=(-4, 0, 0), neck=(-16, 0, 0), head=(-20, 0, 0),
            right_foot=(-0.140, 0.180, 0.12), right_foot_turn=(88, 0, -4), right_knee=(0, -0.7, -0.8), left_foot=(0.150, 0.180, 0.12), left_foot_turn=(88, 0, 8), left_knee=(0, -0.7, -0.8),
            left_wrist=(0.270, -0.880, 0.10), left_elbow=(0.9, 0.5, 0.2), left_hand=(40, 0, -70), left_curl=(6, 8, 4),
            sword=(-0.310, -0.930, 0.090), blade=(0.50, -0.86, 0.0), edge=(-0.86, -0.50, 0.0), right_elbow=(-0.9, 0.5, 0.2),
        )
        gathered = pushing.vary(
            hips=(0.0, -0.420, 0.510), hips_turn=(42, 0, 0), spine=(6, 0, 0), chest=(4, 0, 0), right_foot=(-0.120, -0.420, 0.14), right_foot_turn=(20, 0, -4), right_knee=(-0.4, -1, 0.3),
            left_foot=(0.160, -0.020, 0.12), left_foot_turn=(66, 0, 10), left_knee=(0.1, -1, -0.6), left_wrist=(0.290, -0.860, 0.16), sword=(-0.320, -0.860, 0.300), blade=(0.25, -0.95, 0.15), edge=(-0.20, -0.30, -0.90),
        )
        kneeling = gathered.vary(
            hips=(0.010, -0.410, 0.550), hips_turn=(14, 0, 6), spine=(8, 0, 0), chest=(8, 0, 0), neck=(-8, 0, 0), head=(-10, 0, 0), right_foot=(-0.105, -0.620, 0.09), right_foot_turn=(0, 0, -4), right_knee=(-0.1, -1, 0.3),
            left_foot=(0.160, -0.060, 0.12), left_foot_turn=(60, 0, 14), left_wrist=(0.330, -0.760, 0.680), left_elbow=(0.8, 0.5, -0.2), left_hand=(0, 0, 0), left_curl=(26, 32, 10),
            sword=(-0.250, -0.880, 0.900), blade=(0.10, -0.80, 0.55), edge=(0, -0.55, -0.80), right_elbow=(-0.6, 0.6, -0.5),
        )
        return [(50, pushing, False), (60, gathered, False), (68, kneeling, False)], 84


class Fall(TravellingMotion):
    def __init__(self, kind, guard, course, keys, frames):
        super().__init__(f"{kind}_{course.direction}", frames, False, course.travel, (2, course.lands + 4))
        self.kind = kind
        self.guard = guard
        self.course = course
        self.keys = keys
        self.tumbles = True
        self.blade_length = 0.0
        self.standing_again = None
        self.states = []
        self.ground = None

    def describe(self):
        fall = {"kind": self.kind, "direction": self.course.direction, "lands": self.course.lands, "rests": self.keys[-1][0] if self.standing_again is None else self.standing_again}
        return super().describe() | {"fall": fall}

    def guard_state(self, skeleton, offset=(0.0, 0.0)):
        pose = Pose(skeleton)
        self.guard.apply(pose, 0)
        pose.solve()
        state = BodyState.read(skeleton, pose)
        state.move(np.array(offset))
        return state

    def key_state(self, skeleton, posture, rests):
        pose = Pose(skeleton)
        posture.apply(pose)
        state = BodyState.read(skeleton, pose)
        self.ground.support(pose, state, rests)
        return BodyState.read(skeleton, pose)

    def timeline(self, skeleton):
        guard = self.guard_state(skeleton)
        return [(0, guard), *((frame, self.key_state(skeleton, posture, rests)) for frame, posture, rests in self.keys)]

    def blend(self, skeleton):
        frames, states = zip(*self.timeline(skeleton))
        aligned = [states[0]]
        for state in states[1:]:
            aligned.append(state.aligned_to(aligned[-1]))
        at = np.arange(self.frames + 1, dtype=float)
        curves = {}
        for name in aligned[0].values:
            table = np.array([state.values[name] for state in aligned])
            curves[name] = np.stack([monotone_curve(frames, column, at) for column in table.T], 1)
        return [BodyState(skeleton, {name: curve[frame].copy() for name, curve in curves.items()}) for frame in range(self.frames + 1)]

    def sample(self, skeleton):
        self.ground = Ground(skeleton.body_shape())
        self.ground.blade_length = self.blade_length
        self.ground.propped = self.course.propped
        self.states = self.blend(skeleton)
        return super().sample(skeleton)

    def apply(self, pose, frame):
        state = self.states[frame]
        state.move(-np.array(self.root_offset(frame)))
        self.ground.support(pose, state)


class Knockdown(Fall):
    def __init__(self, guard, course, blade_length=0.0):
        rising, frames = course.rising()
        super().__init__("knockdown", guard, course, [*course.falling(), *course.winded(), *rising], frames)
        self.blade_length = blade_length
        self.standing_again = course.winded()[-1][0]

    def timeline(self, skeleton):
        return [*super().timeline(skeleton), (self.frames, self.guard_state(skeleton, self.travel))]


class Death(Fall):
    def __init__(self, guard, course):
        keys = [*course.falling(), *course.lifeless()]
        super().__init__("death", guard, course, keys, keys[-1][0])
        self.events = {"weapon_dropped": 7}


class EmptyHandedBackward(Backward):
    def winded(self):
        *lying, (frame, stirring, rests) = super().winded()
        return [*lying, (frame, stirring.vary(right_elbow=(-0.2, -0.3, 1)), rests)]


class ShieldedBackward(Backward):
    def __init__(self):
        super().__init__()
        self.propped = ("hand.L",)

    def across_chest(self, keys):
        return [(frame, posture.vary(left_wrist=(0.020, 0.640, 0.345), left_elbow=(1, -0.3, -0.4), left_hand=(0, 0, 0)), rests) for frame, posture, rests in keys]

    def winded(self):
        return self.across_chest(super().winded())

    def lifeless(self):
        return self.across_chest(super().lifeless())


class ShieldedForward(Forward):
    def flat(self):
        return super().flat().vary(left_wrist=(0.520, -1.000, 0.09), left_elbow=(1, 0.3, 0), left_hand=(0, 0, 0))

    def winded(self):
        return [(frame, posture.vary(left_wrist=(0.520, -1.000, 0.09)), rests) for frame, posture, rests in super().winded()]

    def lifeless(self):
        return [(frame, posture.vary(left_wrist=(0.520, -1.060, 0.09), left_hand=(0, 0, 0)), rests) for frame, posture, rests in super().lifeless()]


class StaffForward(Forward):
    def lifeless(self):
        return [(frame, posture.vary(sword=(-0.470, -1.000, 0.07), blade=(0.35, -0.94, 0.0), edge=(-0.94, -0.35, 0.0)), rests) for frame, posture, rests in super().lifeless()]


def fall_motions(guard, blade_length=0.0, courses=None):
    courses = courses or (Backward() if blade_length else EmptyHandedBackward(), Forward())
    return [*(Knockdown(guard, course, blade_length) for course in courses), *(Death(guard, course) for course in courses)]


def unarmed_deaths(calm):
    return [Death(calm, EmptyHandedBackward()), Death(calm, Forward())]
