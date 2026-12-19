import math

import numpy as np
from mathutils import Vector

from common.modelling.gestures import Attitude, StoopedWalk
from common.modelling.motions import Idle, Motion, ease
from common.modelling.swordplay import FightMove, Stance


class VentHatch:
    def __init__(self, skeleton, hinges, axis):
        self.axis = tuple(axis)
        self.names = [f"vent.{index}" for index in range(len(hinges))]
        self.widest = 68.0
        for name, hinge in zip(self.names, hinges):
            skeleton.add_bone(name, hinge, np.asarray(hinge) + np.asarray(axis) * 0.05, "forearm.R")

    def apply(self, motion, poses):
        for pose in poses:
            for index, name in enumerate(self.names):
                opened = ease(pose.openings.get("vents", 0.0) * 1.3 - 0.1 * index)
                pose.rotate_about(name, self.axis, self.widest * opened)
            pose.solve()


class HunchedAttitude(Attitude):
    def __init__(self, **changes):
        super().__init__(**{"spine": (13, 0, 0), "chest": (25, 0, 0), "neck": (17, 0, 0), "head": (-47, 0, 0), **changes})


class HeavyStance(Stance):
    def extra_values(self):
        return {
            "hips": (0.0, -0.010, -0.090), "hips_turn": (8.0, 0.0, 10.0), "torso": (34.0, 0.0, 6.0), "gaze": (-2.0, 0.0),
            "right_foot": (-0.185, 0.150), "left_foot": (0.190, -0.150), "foot_yaw": (-24.0, 12.0),
            "iron_wrist": (-0.420, -0.440, 0.900), "iron_elbow": (-0.85, 0.50, -0.15), "iron_hand": (0.0, 0.0, 0.0), "iron_curl": (1.0,),
            "left_wrist": (0.235, -0.480, 1.130), "left_elbow": (0.70, 0.15, -0.70), "left_hand": (0.0, 0.0, 0.0), "left_curl": (0.9,), "vents": (0.0,),
        }

    def anchors(self):
        return *super().anchors(), "iron_wrist", "left_wrist"

    def pose_feet(self, pose, lifts):
        toe_clearance = [0.086 * math.sin(math.radians(heel)) for heel in self["heels"]]
        super().pose_feet(pose, np.add(lifts, toe_clearance))

    def pose_sword(self, pose):
        pose.rotate("clavicle.R", roll=self["shoulder_lift"][0], yaw=self["shoulder"][0])
        pose.solve()
        for side, part in (("R", "iron"), ("L", "left")):
            pose.place_wrist(side, self[f"{part}_wrist"], Vector(self[f"{part}_elbow"]), *self[f"{part}_hand"])
            grasp = self[f"{part}_curl"][0]
            pose.curl(side, 8 + 66 * grasp, 12 + 74 * grasp, 4 + 30 * grasp)
        pose.openings["vents"] = self["vents"][0]
        pose.solve()


class HeavyGuard(Motion):
    def __init__(self):
        super().__init__("idle_armed", 110, True)

    def apply(self, pose, frame):
        breath = math.sin(frame / self.frames * 2 * math.pi)
        guard = HeavyStance()
        lifted = {name: np.add(guard[name], (0, 0, -0.012 * breath)) for name in ("hips", "iron_wrist", "left_wrist")}
        stance = guard.vary(**lifted)
        stance.pose_body(pose, torso=(1.6 * breath, 0, 0))
        stance.pose_sword(pose)


class HunchedIdle(Motion):
    def __init__(self):
        super().__init__("idle", 130, True)
        self.base = Idle()
        self.base.frames = self.frames
        self.attitude = HunchedAttitude()

    def apply(self, pose, frame):
        breath = math.sin(frame / self.frames * 2 * math.pi - 0.5)
        self.base.apply(pose, frame)
        self.attitude.bend_body(pose)
        pose.add_bend("chest", pitch=1.4 * breath)
        pose.add_bend("upper_arm.R", pitch=-41 + 0.8 * breath, roll=7)
        pose.add_bend("forearm.R", pitch=-9)
        pose.add_bend("upper_arm.L", pitch=-36, roll=-11)
        pose.add_bend("forearm.L", pitch=-22)
        pose.curl("R", 34, 42, 18)
        pose.curl("L", 46, 54, 20)
        pose.solve()


class HeavyWalk(StoopedWalk):
    def __init__(self):
        super().__init__(HunchedAttitude())
        self.name, self.frames = "walk", 38
        self.stance = 0.64
        self.step_front = 0.30
        self.step_back = 0.36
        self.lift = 0.060
        self.strike_pitch = -14.0
        self.push_pitch = 30.0
        self.pelvis_drop = 0.052
        self.bob = 0.020
        self.sway = 0.042
        self.hip_yaw = 6.0
        self.hip_roll = 5.0
        self.chest_yaw = 8.0
        self.lean = 4.0
        self.arm_base = -41.0
        self.arm_swing = 17.0
        self.arm_spread = 10.0
        self.elbow = 24.0
        self.elbow_swing = 8.0
        self.finger_curl = 48.0
        self.refresh_speed()

    def apply(self, pose, frame):
        super(StoopedWalk, self).apply(pose, frame)
        self.attitude.bend_body(pose)


class HeavyRun(HeavyWalk):
    def __init__(self):
        super().__init__()
        self.name, self.frames = "run", 25
        self.stance = 0.46
        self.step_front = 0.36
        self.step_back = 0.48
        self.lift = 0.130
        self.push_pitch = 44.0
        self.pelvis_drop = 0.085
        self.bob = 0.034
        self.sway = 0.024
        self.lean = 13.0
        self.arm_base = -50.0
        self.arm_swing = 30.0
        self.arm_spread = 13.0
        self.elbow = 48.0
        self.elbow_swing = 12.0
        self.finger_curl = 72.0
        self.refresh_speed()


class HeavyMove(FightMove):
    def create_guard(self):
        return HeavyStance()


class Slam(HeavyMove):
    def __init__(self):
        guard = self.create_guard()
        raised = guard.vary(
            iron_wrist=(-0.370, 0.130, 1.990), iron_elbow=(-0.75, -0.60, 0.25), left_wrist=(0.300, -0.560, 1.270), left_curl=0.3, hips=(0, 0.070, -0.050), hips_turn=(-2, 0, -14),
            torso=(-6, 3, -18), upper_torso=(-6, 4, -8), shoulder_lift=20, shoulder=-10, gaze=(4, 0), left_foot=(0.190, -0.200), heels=(10, 0),
        )
        falling = raised.vary(
            iron_wrist=(-0.280, -0.800, 1.480), iron_elbow=(-0.80, -0.10, 0.30), left_wrist=(0.420, -0.300, 0.980), hips=(0, -0.140, -0.200), hips_turn=(16, 0, 8), torso=(26, 0, 4),
            upper_torso=(8, 0, 6), shoulder_lift=14, shoulder=6, left_foot=(0.190, -0.520), heels=(24, 0),
        )
        struck = falling.vary(
            iron_wrist=(-0.210, -0.950, 0.186), iron_elbow=(-0.90, 0.20, 0.30), iron_hand=(0, 0, -6), left_wrist=(0.400, -0.330, 0.600), left_elbow=(0.75, 0.60, 0.10), hips=(0, -0.250, -0.435), hips_turn=(30, 0, 14),
            torso=(40, 0, 10), upper_torso=(9, 0, 10), shoulder_lift=-4, shoulder=14, gaze=(10, 0), heels=(40, 0),
        )
        stuck = struck.vary(left_wrist=(0.235, -0.560, 0.540), left_curl=0.5, gaze=(0, 6), hips=(0, -0.235, -0.425))
        venting = stuck.vary(vents=1, gaze=(-6, 10), torso=(38, 0, 8))
        heaving = venting.vary(hips=(0, -0.225, -0.418), torso=(36, 0, 6))
        cooled = stuck.vary(vents=0, hips=(0, -0.220, -0.412))
        dragged = guard.vary(iron_wrist=(-0.360, -0.700, 0.600), hips=(0, -0.100, -0.170), torso=(34, 0, 4), left_foot=(0.190, -0.330))
        super().__init__("slam", [(15, raised), (18, raised), (21, falling), (24, struck), (30, stuck), (37, venting), (48, heaving), (60, venting), (67, cooled), (80, dragged), (94, guard)], {"hit": [21, 24], "weak_point": [33, 65]})


class Sweep(HeavyMove):
    def __init__(self):
        guard = self.create_guard()
        wound = guard.vary(iron_wrist=(-0.800, 0.160, 1.180), iron_elbow=(-0.30, 0.55, 0.75), left_wrist=(0.200, -0.560, 1.160), hips=(0, 0.040, -0.110), hips_turn=(4, 0, -14), torso=(16, 0, -30), upper_torso=(0, 2, -14), shoulder=-14, shoulder_lift=6, gaze=(0, 6))
        start = wound.vary(iron_wrist=(-0.910, -0.360, 1.130), iron_elbow=(-0.35, 0.55, 0.60), hips=(0, -0.020, -0.130), hips_turn=(8, 0, 0), torso=(20, 0, -12), upper_torso=(0, 0, -4), shoulder=-2, right_foot=(-0.185, -0.050))
        middle = guard.vary(iron_wrist=(-0.320, -1.000, 1.020), iron_elbow=(-0.70, 0.30, 0.60), left_wrist=(0.400, -0.300, 1.060), hips=(0, -0.100, -0.150), hips_turn=(10, 0, 18), torso=(26, 0, 8), upper_torso=(2, 0, 10), shoulder=12, right_foot=(-0.185, -0.200))
        end = guard.vary(iron_wrist=(0.330, -0.860, 0.960), iron_elbow=(-0.55, -0.20, 0.75), left_wrist=(0.500, -0.060, 1.040), left_elbow=(0.60, 0.60, -0.50), hips=(0, -0.120, -0.160), hips_turn=(10, 0, 30), torso=(28, 0, 22), upper_torso=(4, -3, 22), shoulder=18, right_foot=(-0.185, -0.200))
        rest = end.vary(iron_wrist=(0.370, -0.760, 0.930), upper_torso=(5, -4, 26))
        super().__init__("sweep", [(13, wound), (16, start), (19, middle), (22, end), (27, rest), (46, guard)], {"hit": [15, 22]})


class BreakThrough(HeavyMove):
    def __init__(self):
        guard = self.create_guard()
        travel = (0.0, -1.50)
        coiled = guard.vary(iron_wrist=(-0.500, 0.020, 1.020), iron_elbow=(-0.55, 0.80, 0.10), left_wrist=(0.230, -0.500, 1.180), hips=(0, 0.080, -0.180), hips_turn=(10, 0, -12), torso=(28, 0, -22), shoulder=-12, left_foot=(0.190, -0.200))
        striding = coiled.vary(iron_wrist=(-0.520, -0.460, 1.060), hips=(0, -0.440, -0.150), hips_turn=(14, 0, -10), torso=(30, 0, -22), left_foot=(0.190, -0.820), heels=(34, 0), left_wrist=(0.230, -1.000, 1.180))
        smashing = guard.moved(travel).vary(
            iron_wrist=(-0.230, -2.270, 1.190), iron_elbow=(-0.75, 0.25, -0.50), left_wrist=(0.420, -1.500, 1.060), hips=(0, -1.380, -0.190), hips_turn=(14, 0, 24), torso=(26, 0, 20), upper_torso=(0, 0, 12),
            shoulder=18, right_foot=(-0.185, -1.900), left_foot=(0.190, -0.900), heels=(0, 36),
        )
        through = smashing.vary(iron_wrist=(-0.200, -2.210, 1.050), hips=(0, -1.420, -0.200), torso=(30, 0, 22))
        settling = guard.moved(travel).vary(right_foot=(-0.185, -1.650), hips=(0, -1.480, -0.130))
        super().__init__("break_through", [(12, coiled), (16, coiled), (23, striding), (30, smashing), (34, through), (45, settling), (56, guard)], {"break": [27, 34]}, travel, (14, 32))
        self.step_height = 0.12


class IronBlock(HeavyMove):
    def __init__(self):
        guard = self.create_guard()
        raised = guard.vary(iron_wrist=(-0.060, -0.600, 1.470), iron_elbow=(-0.80, -0.35, -0.60), left_wrist=(0.200, -0.330, 1.180), hips=(0, 0.000, -0.130), torso=(24, 0, 18), shoulder=14, shoulder_lift=10, gaze=(4, 0))
        struck = raised.vary(iron_wrist=(-0.055, -0.560, 1.440), hips=(0, 0.035, -0.150), torso=(19, 0, 17))
        super().__init__("block", [(9, raised), (12, raised), (14, struck), (19, raised), (24, raised), (38, guard)], {"block": [7, 24]})


class Overload(HeavyMove):
    def __init__(self):
        guard = self.create_guard()
        seized = guard.vary(iron_wrist=(-0.320, -0.630, 1.360), iron_elbow=(-0.85, 0.10, -0.50), iron_curl=0.1, left_wrist=(0.170, -0.430, 1.080), left_curl=0.3, vents=0.7, hips=(0, 0.030, -0.080), torso=(12, -6, -6), gaze=(8, -14))
        clutching = seized.vary(iron_wrist=(-0.340, -0.520, 1.260), left_wrist=(-0.060, -0.500, 1.290), left_elbow=(0.55, -0.10, -0.80), left_curl=0.6, vents=1, hips=(0, 0.020, -0.150), torso=(30, -8, -10), gaze=(16, -16))
        wrenched = clutching.vary(iron_wrist=(-0.420, -0.420, 1.060), left_wrist=(-0.120, -0.470, 1.100), torso=(20, -10, -16), gaze=(2, -10), hips=(0, 0.050, -0.110))
        dropped = self.fallen_stance()
        sagging = dropped.vary(hips=(0, -0.015, -0.474), torso=(46, -4, -2))
        super().__init__("overload", [(10, seized), (20, clutching), (30, wrenched), (40, clutching), (56, sagging), (66, dropped), (84, dropped), (90, guard)], {"defeated": [56, 90]})
        self.keys = [*self.keys[:-2], (89, dropped), (90, dropped)]

    @staticmethod
    def fallen_stance():
        return HeavyStance(
            iron_wrist=(-0.480, -0.420, 0.208), iron_elbow=(-0.80, 0.50, 0.10), iron_hand=(0, 24, 0), iron_curl=0.25, left_wrist=(0.250, -0.440, 0.640), left_elbow=(0.80, 0.30, -0.20), left_hand=(20, 10, 0), left_curl=0.25,
            vents=1, hips=(0, 0.000, -0.458), hips_turn=(12, -5, 0), torso=(43, -7, -4), gaze=(24, 0), right_foot=(-0.170, 0.420), left_foot=(0.210, -0.270), foot_yaw=(-4, 14), heels=(72, 0),
        )

    def apply(self, pose, frame):
        shudder = math.sin(math.pi * np.clip((frame - 4) / 44, 0, 1)) * 0.014
        x, y = math.sin(frame * 2.6) * shudder, math.sin(frame * 1.9 + 1) * shudder
        stance = self.stance_at(frame)
        stance = stance.vary(iron_wrist=np.add(stance["iron_wrist"], (x, y, -x)), left_wrist=np.add(stance["left_wrist"], (x * 0.6, y * 0.6, -x * 0.6)))
        stance.pose_body(pose, torso=(x * 70, y * 70, 0), lifts=self.foot_lifts(frame))
        stance.pose_sword(pose)


class Overloaded(Motion):
    def __init__(self):
        super().__init__("idle_overloaded", 120, True)

    def apply(self, pose, frame):
        breath = math.sin(frame / self.frames * 2 * math.pi)
        stance = Overload.fallen_stance()
        stance = stance.vary(left_wrist=np.add(stance["left_wrist"], (0, 0, 0.004 * breath)))
        stance.pose_body(pose, torso=(2.4 * breath, 0, 0))
        stance.pose_sword(pose)


def heavy_motions():
    return [HunchedIdle(), HeavyWalk(), HeavyRun(), HeavyGuard(), Slam(), Sweep(), BreakThrough(), IronBlock(), Overload(), Overloaded()]
