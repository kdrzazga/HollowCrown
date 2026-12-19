import math

from mathutils import Matrix, Vector

from common.modelling.motions import Idle, Motion, Run, Walk, ease
from common.modelling.swordplay import Cut, Dodge, Feint, Guard, Lunge, Riposte, SheatheSword, SwordHold, Thrust, dodges
from common.modelling.wardenplay import WardenDraw, WardenMove, WardenStance


class ShieldStance(WardenStance):
    def extra_values(self):
        return {"shield": (-0.077, -0.210, 1.290), "shield_elbow": (0.90, -0.30, -0.10)}

    def pose_support(self, pose, grip):
        self.hold_shield(pose)

    def hold_shield(self, pose):
        chest = pose.delta["chest"]
        pose.curl("L", 70, 84, 30)
        pose.reach("upper_arm.L", "forearm.L", "hand.L", chest @ Vector(self["shield"]), chest.to_3x3() @ Vector(self["shield_elbow"]), (0, 1, 0))


class ShieldCarried(Motion):
    def __init__(self, base, swing, spread, elbow):
        super().__init__(base.name, base.frames, base.loops)
        self.base = base
        self.speed = base.speed
        self.swing, self.spread, self.elbow = swing, spread, elbow

    def apply(self, pose, frame):
        self.base.apply(pose, frame)
        sway = math.sin(2 * math.pi * frame / self.frames) * (1.5 if self.speed else 0.5)
        pose.rotate("upper_arm.L", pitch=self.swing + sway, roll=-self.spread)
        pose.rotate("forearm.L", pitch=-self.elbow)
        pose.curl("L", 70, 84, 30)
        pose.solve()


class SwordAndShield(Motion):
    def __init__(self, base, name):
        super().__init__(name, base.frames, base.loops)
        self.base = base
        self.speed = base.speed
        self.sword = SwordHold()
        self.stance = ShieldStance()

    def apply(self, pose, frame):
        self.base.apply(pose, frame)
        self.sword.apply(pose)
        self.stance.hold_shield(pose)
        pose.solve()


class ShieldMove(WardenMove):
    def __init__(self, name, keys, windows, travel=(0.0, 0.0), travel_frames=(0, 1)):
        super().__init__(name, [(frame, ShieldStance(**stance.values)) for frame, stance in keys], windows, travel, travel_frames)

    def create_guard(self):
        return ShieldStance()

    def create_grips(self):
        grips = super().create_grips()
        opened = {"shield": (0.170, -0.170, 1.230), "shield_elbow": (0.80, 0.30, -0.40)}
        for frame in (5, 7, 10):
            grips["riposte"][frame] |= opened
        return grips


class ShieldThrust(Thrust, ShieldMove):
    pass


class ShieldCut(Cut, ShieldMove):
    pass


class ShieldLunge(Lunge, ShieldMove):
    pass


class ShieldFeint(Feint, ShieldMove):
    pass


class ShieldRiposte(Riposte, ShieldMove):
    pass


class ShieldDodge(Dodge, ShieldMove):
    pass


class ShieldBlock(ShieldMove):
    def __init__(self):
        guard = self.create_guard()
        raised = guard.vary(sword=(-0.270, -0.280, 1.080), shield=(-0.110, -0.180, 1.610), shield_elbow=(0.60, -0.40, -0.60), hips=(0, -0.010, -0.120), torso=(8, 0, -10), gaze=(4, 0))
        struck = raised.vary(shield=(-0.105, -0.140, 1.580), hips=(0, 0.045, -0.150), torso=(2, 0, -12))
        super().__init__("block", [(5, raised), (9, raised), (12, struck), (17, raised), (24, raised), (34, guard)], {"block": [4, 25]})

    def create_grips(self):
        return {}


class ShieldBash(ShieldMove):
    def __init__(self):
        guard = self.create_guard()
        coiled = guard.vary(shield=(0.000, -0.190, 1.330), hips=(0, 0.030, -0.100), hips_turn=(4, 0, 12), torso=(4, 0, 14))
        struck = guard.vary(sword=(-0.360, -0.400, 1.110), blade=(-0.12, -0.74, 0.66), shield=(0.160, -0.260, 1.520), shield_elbow=(0.60, -0.40, -0.60), hips=(0, -0.300, -0.130), hips_turn=(8, 0, -14), torso=(12, 0, -22), left_foot=(0.135, -0.470), foot_yaw=(-14, 4), heels=(20, 0))
        back = guard.vary(sword=(-0.290, -0.440, 1.140), hips=(0, -0.130, -0.100), left_foot=(0.135, -0.470), foot_yaw=(-8, 14))
        super().__init__("shield_bash", [(7, coiled), (13, struck), (16, struck), (23, back), (34, guard)], {"shove": [11, 16]})


class ShieldDraw(WardenDraw):
    def __init__(self, blade_length, girth, carried):
        super().__init__(blade_length, girth)
        self.guard = ShieldStance()
        self.carried = carried

    def move_left_hand(self, pose, frame, scabbard):
        pose.rotate("upper_arm.L", pitch=self.carried.swing, roll=-self.carried.spread)
        pose.rotate("forearm.L", pitch=-self.carried.elbow)
        pose.curl("L", 70, 84, 30)
        pose.solve()
        raised = ease((frame - self.clear) / (self.frames - self.clear))
        if raised:
            self.raise_shield(pose, raised)
        amount = ease(frame / (self.grab - 2)) * (1 - ease((frame - self.clear) / (self.frames - 3 - self.clear)))
        if amount:
            self.hold_sheath(pose, scabbard, amount)

    def raise_shield(self, pose, amount):
        chest = pose.delta["chest"]
        target = pose.point("hand.L").lerp(chest @ Vector(self.guard["shield"]), amount)
        elbow = self.elbow_direction(pose, "L").lerp((chest.to_3x3() @ Vector(self.guard["shield_elbow"])).normalized(), amount)
        pose.reach("upper_arm.L", "forearm.L", "hand.L", target, elbow, (0, 1, 0))
        pose.solve()


def shield_motions(blade_length, girth):
    carried = ShieldCarried(Idle(), 4.0, 8.0, 16.0)
    draw = ShieldDraw(blade_length, girth, carried)
    return [
        carried, ShieldCarried(Walk(), 4.0, 10.0, 24.0), ShieldCarried(Run(), 2.0, 14.0, 76.0),
        Guard(ShieldStance()), SwordAndShield(Walk(), "walk_armed"), SwordAndShield(Run(), "run_armed"), draw, SheatheSword(draw),
        ShieldThrust(), ShieldCut(), ShieldLunge(), ShieldFeint(), ShieldBlock(), ShieldRiposte(), ShieldBash(), *dodges(ShieldDodge),
    ]
