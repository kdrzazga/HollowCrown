from mathutils import Vector

from common.modelling.motions import Motion, ease, grip_frame
from common.modelling.swordplay import Dodge, FightMove, Guard, SheatheSword
from common.modelling.wardenplay import WardenDraw, WardenStance


class AxeStance(WardenStance):
    def __init__(self, **changes):
        grip = {
            "sword": (-0.170, -0.360, 1.060), "blade": (0.30, -0.42, 0.86), "edge": (0.05, -0.90, -0.43),
            "elbow": (-0.75, 0.35, -0.55), "slant": (20,), "support": (1.0,), "left_arm": (10, 20, 60),
        }
        super().__init__(**{**grip, **changes})
        self.lower_hand = 0.30
        self.lower_pole = (0.70, 0.30, -0.65)

    def pose_support(self, pose, grip):
        amount = self["support"][0]
        pose.curl("L", 26 + 40 * amount, 32 + 50 * amount, 10 + 22 * amount)
        if amount < 0.01:
            return
        pose.solve()
        axes = grip.to_3x3()
        haft, knuckles = axes.col[1].normalized(), axes.col[2]
        lower = grip_frame(grip.translation - haft * self.lower_hand, haft, knuckles)
        pose.approach_grip("L", lower, self.lower_pole, 0.0, amount)


class AxeMove(FightMove):
    def create_guard(self):
        return AxeStance()


class AxeCut(AxeMove):
    def __init__(self):
        guard = AxeStance()
        raised = guard.vary(sword=(-0.240, -0.060, 1.560), blade=(-0.15, 0.45, 0.88), edge=(0.0, -0.88, 0.47), elbow=(-0.85, 0.10, -0.40), hips=(0, 0.040, -0.050), torso=(-4, 2, -20), upper_torso=(-6, 4, -14), shoulder=-14, shoulder_lift=14)
        swing = guard.vary(sword=(-0.120, -0.500, 1.300), blade=(0.25, -0.75, 0.60), edge=(0.0, -0.60, -0.80), elbow=(-0.70, 0.10, -0.65), hips=(0, -0.080, -0.080), torso=(6, 0, 0), right_foot=(-0.105, -0.330))
        hit = guard.vary(sword=(0.020, -0.550, 0.950), blade=(0.35, -0.85, -0.40), edge=(0.10, -0.30, -0.95), elbow=(-0.60, 0.05, -0.80), hips=(0, -0.140, -0.130), hips_turn=(6, 0, 22), torso=(14, -1, 18), right_foot=(-0.105, -0.400))
        rest = hit.vary(sword=(0.060, -0.480, 0.850), blade=(0.30, -0.70, -0.65))
        super().__init__("axe_cut", [(9, raised), (12, swing), (14, hit), (18, rest), (34, guard)], {"hit": [11, 15]})


class AxeSweep(AxeMove):
    def __init__(self):
        guard = AxeStance()
        wound = guard.vary(sword=(-0.400, -0.100, 1.200), blade=(-0.85, 0.35, 0.35), edge=(0.30, -0.95, 0.0), elbow=(-0.80, 0.40, -0.40), hips=(0, 0.020, -0.060), torso=(2, 0, -26), upper_torso=(0, 0, -14), shoulder=-10)
        strike = guard.vary(sword=(-0.120, -0.450, 1.150), blade=(0.05, -1.0, 0.15), edge=(1.0, 0.0, 0.0), elbow=(-0.60, 0.20, -0.75), hips=(0, -0.080, -0.080), torso=(6, 0, 2), right_foot=(-0.105, -0.320))
        follow = guard.vary(sword=(0.150, -0.350, 1.100), blade=(0.90, -0.35, 0.15), edge=(0.30, 0.95, 0.0), elbow=(-0.50, 0.10, -0.85), hips=(0, -0.100, -0.090), torso=(8, 0, 26), upper_torso=(2, 0, 12), right_foot=(-0.105, -0.320))
        super().__init__("axe_thrust", [(7, wound), (11, strike), (14, follow), (17, follow), (30, guard)], {"hit": [9, 14]})


class AxeSmash(AxeMove):
    def __init__(self):
        guard = AxeStance()
        raised = guard.vary(sword=(-0.120, 0.000, 1.700), blade=(0.05, 0.70, 0.70), edge=(0.0, -0.70, 0.70), elbow=(-0.80, 0.20, -0.30), hips=(0, 0.060, -0.060), torso=(-8, 0, -6), upper_torso=(-8, 0, 0), shoulder_lift=18)
        hit = guard.vary(sword=(-0.050, -0.750, 0.900), blade=(0.05, -0.70, -0.70), edge=(0.0, -0.70, -0.70), elbow=(-0.50, 0.10, -0.85), hips=(0, -0.300, -0.200), hips_turn=(8, 0, 14), torso=(20, 0, 10), right_foot=(-0.105, -0.600), heels=(0, 12))
        super().__init__("axe_lunge", [(10, raised), (15, hit), (19, hit), (36, guard)], {"hit": [12, 18]})


class AxeFeint(AxeMove):
    def __init__(self):
        guard = AxeStance()
        fake = guard.vary(sword=(-0.150, -0.150, 1.500), blade=(0.0, 0.40, 0.92), edge=(0.0, -0.92, 0.40), hips=(0, 0.020, -0.060), torso=(-2, 0, -8))
        wound = guard.vary(sword=(-0.380, -0.150, 1.180), blade=(-0.85, 0.30, 0.40), edge=(0.30, -0.95, 0.0), hips=(0, 0.010, -0.070), torso=(2, 0, -24))
        hit = guard.vary(sword=(-0.100, -0.500, 1.120), blade=(0.10, -1.0, 0.10), edge=(1.0, 0.0, 0.0), elbow=(-0.60, 0.20, -0.75), hips=(0, -0.120, -0.100), torso=(8, 0, 10), right_foot=(-0.105, -0.400))
        follow = hit.vary(sword=(0.120, -0.380, 1.080), blade=(0.90, -0.35, 0.10), edge=(0.30, 0.95, 0.0), torso=(8, 0, 24))
        super().__init__("axe_feint", [(6, fake), (11, wound), (17, hit), (19, hit), (24, follow), (32, guard)], {"feint": [3, 8], "hit": [15, 19]})


class AxeBlock(AxeMove):
    def __init__(self):
        guard = AxeStance()
        raised = guard.vary(sword=(-0.250, -0.380, 1.450), blade=(1.0, -0.05, 0.12), edge=(0.0, -0.30, 0.95), elbow=(-0.85, 0.20, -0.45), hips=(0, -0.030, -0.090), torso=(3, 0, 0))
        struck = raised.vary(sword=(-0.245, -0.320, 1.400), hips=(0, 0.030, -0.130), torso=(-3, 0, 0))
        super().__init__("axe_block", [(6, raised), (8, raised), (10, struck), (14, raised), (17, raised), (27, guard)], {"block": [5, 17]})


class AxeRiposte(AxeMove):
    def __init__(self):
        guard = AxeStance()
        parry = guard.vary(sword=(-0.200, -0.420, 1.300), blade=(1.0, -0.10, 0.25), edge=(0.0, -0.95, 0.30), hips=(0, 0.015, -0.070), torso=(3, 0, 10))
        raised = guard.vary(sword=(-0.240, -0.080, 1.540), blade=(-0.15, 0.45, 0.88), edge=(0.0, -0.88, 0.47), hips=(0, 0.020, -0.060), torso=(-2, 0, -16))
        hit = guard.vary(sword=(0.020, -0.580, 0.960), blade=(0.35, -0.85, -0.40), edge=(0.10, -0.30, -0.95), elbow=(-0.60, 0.05, -0.80), hips=(0, -0.160, -0.130), hips_turn=(6, 0, 22), torso=(14, -1, 18), right_foot=(-0.105, -0.420))
        super().__init__("axe_riposte", [(5, parry), (7, parry), (11, raised), (15, hit), (17, hit), (30, guard)], {"parry": [2, 8], "hit": [13, 17]})


class AxeDodge(Dodge, AxeMove):
    def hand_pull(self):
        return 0.03


class AxeGuard(Guard):
    def __init__(self):
        super().__init__(AxeStance())
        self.name = "idle_axe"


class AxeHold:
    def __init__(self):
        self.stance = AxeStance(sword=(-0.200, -0.300, 1.040), blade=(0.25, -0.35, 0.90), edge=(0.05, -0.93, -0.36))

    def apply(self, pose):
        pose.curl("R", 74, 88, 34)
        grip = pose.delta["chest"] @ self.stance.grip()
        pose.place_grip("R", grip, Vector(self.stance["elbow"]), self.stance["slant"][0])
        pose.solve()
        self.stance.pose_support(pose, pose.matrix("grip.R"))
        pose.solve()


class AxeWalk(Motion):
    def __init__(self, base, name):
        super().__init__(name, base.frames, base.loops)
        self.base = base
        self.speed = base.speed
        self.hold = AxeHold()

    def apply(self, pose, frame):
        self.base.apply(pose, frame)
        self.hold.apply(pose)


class AxeDraw(WardenDraw):
    def __init__(self, haft_length, girth):
        super().__init__(haft_length, girth)
        self.name = "axe_draw"
        self.guard = AxeStance()
        self.join_from = 36

    def apply(self, pose, frame):
        super().apply(pose, frame)
        joined = ease((frame - self.join_from) / (self.frames - self.join_from))
        if joined > 0:
            self.guard.vary(support=joined).pose_support(pose, pose.matrix("grip.R"))
            pose.solve()


class AxeSheathe(SheatheSword):
    def __init__(self, draw):
        super().__init__(draw)
        self.name = "axe_sheathe"


def axe_motions(walk, run, girth):
    draw = AxeDraw(0.82, girth)
    dodges = [AxeDodge("axe_dodge_left", (0.70, 0.0), "left_foot", 9), AxeDodge("axe_dodge_right", (-0.70, 0.0), "right_foot", -9), AxeDodge("axe_dodge_back", (0.0, 0.75), "left_foot", 0)]
    return [
        AxeGuard(), AxeWalk(walk, "walk_axe"), AxeWalk(run, "run_axe"), draw, AxeSheathe(draw),
        AxeCut(), AxeSweep(), AxeSmash(), AxeFeint(), AxeBlock(), AxeRiposte(), *dodges,
    ]
