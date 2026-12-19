import math

import numpy as np
from mathutils import Matrix, Vector

from common.modelling.motions import Idle, Motion, blend_frames, ease, grip_frame, key
from common.modelling.sculpting import monotone_curve
from common.modelling.skeleton import Pose


class Stance:
    def __init__(self, **changes):
        self.values = {
            "sword": (-0.200, -0.420, 1.160), "blade": (0.12, -0.80, 0.58), "edge": (0.0, -0.58, -0.80),
            "elbow": (-0.60, 0.30, -0.75), "slant": (15.0,),
            "hips": (0.0, -0.020, -0.055), "hips_turn": (3.0, 0.0, 18.0), "torso": (4.0, 0.0, 6.0), "upper_torso": (0.0, 0.0, 0.0), "shoulder": (0.0,), "shoulder_lift": (0.0,), "gaze": (0.0, 0.0),
            "right_foot": (-0.105, -0.200), "left_foot": (0.135, 0.250), "foot_yaw": (-4.0, 32.0), "heels": (0.0, 0.0),
            "left_arm": (-10.0, 14.0, 45.0), "support": (0.0,),
        }
        self.values |= self.extra_values()
        unknown = set(changes) - set(self.values)
        if unknown:
            raise ValueError(f"Unknown stance fields: {sorted(unknown)}")
        for name, value in changes.items():
            self.values[name] = tuple(np.atleast_1d(np.asarray(value, float)))

    def extra_values(self):
        return {}

    def anchors(self):
        return "sword", "hips", "right_foot", "left_foot"

    def __getitem__(self, name):
        return self.values[name]

    def vary(self, **changes):
        return type(self)(**{**self.values, **changes})

    def moved(self, offset):
        x, y = offset
        shifted = {name: (self[name][0] + x, self[name][1] + y, *self[name][2:]) for name in self.anchors()}
        return self.vary(**shifted)

    def blend(self, other, amount):
        return type(self)(**{name: np.asarray(value) * (1 - amount) + np.asarray(other[name]) * amount for name, value in self.values.items()})

    def grip(self):
        return grip_frame(self["sword"], self["blade"], self["edge"])

    def pose_body(self, pose, torso=(0, 0, 0), gaze=(0, 0), lifts=(0, 0)):
        pitch, roll, yaw = self["hips_turn"]
        pose.rotate("hips", pitch=pitch, roll=roll, yaw=yaw, shift=self["hips"])
        bend, tilt, twist = (a + b for a, b in zip(self["torso"], torso))
        pose.rotate("spine", pitch=bend * 0.45, roll=tilt * 0.45, yaw=twist * 0.45)
        upper_bend, upper_tilt, upper_twist = self["upper_torso"]
        pose.rotate("chest", pitch=bend * 0.55 + upper_bend, roll=tilt * 0.55 + upper_tilt, yaw=twist * 0.55 + upper_twist)
        look_down, look_aside = (a + b for a, b in zip(self["gaze"], gaze))
        lean, turn, side = pitch + self["torso"][0] + upper_bend, yaw + self["torso"][2] + upper_twist, roll + self["torso"][1] + upper_tilt
        pose.rotate("neck", pitch=-lean * 0.4 + look_down * 0.4, roll=-side * 0.4, yaw=-turn * 0.45 + look_aside * 0.4)
        pose.rotate("head", pitch=-lean * 0.5 + look_down * 0.6, roll=-side * 0.4, yaw=-turn * 0.50 + look_aside * 0.6)
        swing, spread, elbow = self["left_arm"]
        pose.rotate("upper_arm.L", pitch=swing, roll=-spread)
        pose.rotate("forearm.L", pitch=-elbow)
        pose.solve()
        self.pose_feet(pose, lifts)
        pose.solve()

    def pose_feet(self, pose, lifts):
        for index, side in enumerate("RL"):
            x, y = self["right_foot" if side == "R" else "left_foot"]
            yaw, pitch = self["foot_yaw"][index], self["heels"][index]
            turn = Matrix.Rotation(math.radians(yaw), 3, "Z")
            rise = Matrix.Rotation(math.radians(pitch), 3, "X")
            ankle = Vector((x, y, 0)) + turn @ (Vector((0, -0.145, 0)) + rise @ Vector((0, 0.145, 0.09)))
            ankle.z += lifts[index]
            pose.place_foot(side, ankle, pitch, turn @ Vector((0, -1, 0)), yaw)

    def pose_sword(self, pose):
        pose.rotate("clavicle.R", roll=self["shoulder_lift"][0], yaw=self["shoulder"][0])
        pose.curl("R", 74, 88, 34)
        pose.solve()
        grip = self.grip()
        pose.place_grip("R", grip, self["elbow"], self["slant"][0])
        self.pose_support(pose, grip)
        pose.solve()

    def pose_support(self, pose, grip):
        amount = self["support"][0]
        pose.curl("L", 26 - 8 * amount, 32 - 14 * amount, 10)
        if amount < 0.01:
            return
        pose.solve()
        blade = (grip.to_3x3() @ Vector((0, 1, 0))).normalized()
        palm = grip_frame(grip.translation + blade * 0.44, -blade, (0, -0.30, 0.95))
        pose.place_grip("L", blend_frames(pose.matrix("grip.L"), palm, amount), (0.80, 0.10, -0.60))


class SwordHold:
    def __init__(self):
        self.position = (-0.275, -0.300, 1.140)
        self.blade = (0.10, -0.60, 0.79)
        self.knuckles = (0.0, -0.79, -0.60)
        self.pole = (-0.60, 0.25, -0.75)
        self.slant = 0.0

    def apply(self, pose):
        pose.curl("R", 74, 88, 34)
        pose.place_grip("R", pose.delta["chest"] @ grip_frame(self.position, self.blade, self.knuckles), self.pole, self.slant)
        pose.solve()


class Armed(Motion):
    def __init__(self, base, hold, name):
        super().__init__(name, base.frames, base.loops)
        self.base = base
        self.speed = base.speed
        self.hold = hold

    def apply(self, pose, frame):
        self.base.apply(pose, frame)
        self.hold.apply(pose)


class Guard(Motion):
    def __init__(self, stance):
        super().__init__("idle_armed", 90, True)
        self.stance = stance

    def apply(self, pose, frame):
        breath = math.sin(frame / self.frames * 2 * math.pi)
        x, y, z = self.stance["hips"]
        hand_x, hand_y, hand_z = self.stance["sword"]
        stance = self.stance.vary(hips=(x, y, z - 0.008 * breath), sword=(hand_x, hand_y + 0.006 * breath, hand_z - 0.012 * breath))
        stance.pose_body(pose, torso=(1.2 * breath, 0, 0))
        if "sheath" in pose.parents:
            pose.rotate("sheath", pitch=2.0 + 0.5 * breath)
        stance.pose_sword(pose)


class FightMove(Motion):
    def __init__(self, name, keys, windows, travel=(0.0, 0.0), travel_frames=(0, 1)):
        self.guard = self.create_guard()
        self.travel = travel
        self.travel_frames = travel_frames
        last = keys[-1][0]
        ending = self.guard.moved(travel)
        self.keys = [(0, self.guard), (1, self.guard), *keys[:-1], (last - 1, ending), (last, ending)]
        super().__init__(name, last, False)
        self.windows = windows
        self.step_height = 0.30

    def create_guard(self):
        return Stance()

    def describe(self):
        details = super().describe() | {"windows": self.windows}
        if any(self.travel):
            details |= {"travel": list(self.travel), "travel_frames": list(self.travel_frames)}
        return details

    def root_offset(self, frame):
        start, end = self.travel_frames
        amount = ease((frame - start) / (end - start))
        return self.travel[0] * amount, self.travel[1] * amount

    def wind(self, frame):
        before, after = self.root_offset(frame), self.root_offset(frame + 1)
        return np.array([(before[0] - after[0]) * self.fps, (before[1] - after[1]) * self.fps, 0.0])

    def stance_at(self, frame):
        frames = [at for at, _ in self.keys]
        blended = {}
        for name in self.guard.values:
            table = np.array([stance[name] for _, stance in self.keys])
            blended[name] = [float(monotone_curve(frames, column, np.array(float(frame)))) for column in table.T]
        return type(self.guard)(**blended)

    def swing_sheath(self, pose, frame):
        earlier, stance = self.stance_at(max(0, frame - 3))["hips"], self.stance_at(frame)
        hips, foot = stance["hips"], stance["left_foot"]
        trailing = np.clip(30 * (foot[1] - hips[1] - 0.270), 0, 12)
        pitch = np.clip(2.0 - 55.0 * (hips[1] - earlier[1]), -2, 14) + trailing
        yaw = np.clip(-40.0 * (hips[0] - earlier[0]), -10, 10)
        aside = np.clip(38 * (foot[0] - hips[0] - 0.135), 0, 20)
        behind = np.clip(20 * (foot[1] - hips[1] - 0.270), 0, 9)
        crouch = np.clip(45 * (-0.055 - hips[2]), 0, 8)
        pose.rotate("sheath", pitch=float(pitch), roll=-float(min(aside + behind + crouch, 28)), yaw=float(yaw))

    def foot_lifts(self, frame):
        lifts = [0.0, 0.0]
        for (start, first), (end, second) in zip(self.keys, self.keys[1:]):
            if not start <= frame <= end:
                continue
            for index, name in enumerate(("right_foot", "left_foot")):
                distance = math.dist(first[name], second[name])
                if distance > 0.02:
                    lifts[index] = max(lifts[index], min(0.09, self.step_height * distance) * math.sin(math.pi * (frame - start) / (end - start)))
        return lifts

    def apply(self, pose, frame):
        x, y = self.root_offset(frame)
        stance = self.stance_at(frame).moved((-x, -y))
        stance.pose_body(pose, lifts=self.foot_lifts(frame))
        if "sheath" in pose.parents:
            self.swing_sheath(pose, frame)
        stance.pose_sword(pose)


class Thrust(FightMove):
    def __init__(self):
        guard = Stance()
        coil = guard.vary(sword=(-0.235, -0.270, 1.210), blade=(0.10, -0.97, 0.20), edge=(0.0, -0.20, -0.97), slant=32, hips=(0, 0.020, -0.065), torso=(2, 0, -12))
        hit = guard.vary(sword=(-0.090, -0.920, 1.330), blade=(0.03, -1.0, 0.01), edge=(0.0, 0.0, -1.0), slant=48, elbow=(-0.45, 0.20, -0.85), hips=(0, -0.090, -0.070), torso=(9, 0, 24), shoulder=14, left_arm=(14, 22, 40))
        super().__init__("thrust", [(5, coil), (10, hit), (12, hit), (22, guard)], {"hit": [8, 12]})


class ArcMove(FightMove):
    def swing(self, stance, angle, **changes):
        turn = math.radians(angle)
        aside, up = math.sin(self.diagonal), math.cos(self.diagonal)
        blade = (-aside * math.sin(turn), -math.cos(turn), up * math.sin(turn))
        edge = (aside * math.cos(turn), -math.sin(turn), -up * math.cos(turn))
        return stance.vary(blade=blade, edge=edge, **changes)


class Cut(ArcMove):
    def __init__(self):
        self.diagonal = math.radians(45)
        guard = Stance()
        raised = self.swing(guard, 105, sword=(-0.360, -0.130, 1.600), slant=10, elbow=(-0.90, 0.25, -0.30), hips=(0, 0.035, -0.045), hips_turn=(1, 0, 6), torso=(-3, 1, -14), upper_torso=(-6, 5, -24), shoulder=-16, shoulder_lift=16, left_arm=(-36, 18, 50))
        start = self.swing(guard, 62, sword=(-0.350, -0.390, 1.590), slant=15, elbow=(-0.90, 0.15, -0.40), hips=(0, -0.030, -0.055), hips_turn=(2, 0, 13), torso=(1, 1, -5), upper_torso=(-1, 3, -12), shoulder=-6, shoulder_lift=13, right_foot=(-0.105, -0.300), left_arm=(-18, 18, 50))
        middle = self.swing(guard, 2, sword=(-0.150, -0.700, 1.330), slant=30, elbow=(-0.75, 0.15, -0.65), hips=(0, -0.120, -0.090), hips_turn=(4, 0, 21), torso=(6, 0, 6), upper_torso=(4, 0, 8), shoulder=9, shoulder_lift=3, right_foot=(-0.105, -0.400), left_arm=(12, 22, 50))
        end = self.swing(guard, -58, sword=(0.160, -0.570, 1.000), slant=30, elbow=(-0.65, 0.05, -0.75), hips=(0, -0.130, -0.110), hips_turn=(5, 0, 25), torso=(10, -1, 13), upper_torso=(9, -5, 22), shoulder=17, shoulder_lift=-5, right_foot=(-0.105, -0.400), left_arm=(30, 28, 45))
        rest = self.swing(end, -68, sword=(0.190, -0.500, 0.970), upper_torso=(10, -6, 26))
        super().__init__("cut", [(8, raised), (10, start), (12, middle), (14, end), (17, rest), (31, guard)], {"hit": [10, 14]})


class Lunge(FightMove):
    def __init__(self):
        guard = Stance()
        coil = guard.vary(sword=(-0.225, -0.300, 1.230), blade=(0.08, -0.98, 0.14), edge=(0.0, -0.14, -0.98), slant=34, hips=(0, 0.060, -0.085), torso=(2, 0, -8), left_arm=(10, 22, 50))
        extend = guard.vary(sword=(-0.110, -0.900, 1.300), blade=(0.04, -1.0, 0.02), edge=(0, 0, -1), slant=48, hips=(0, -0.160, -0.120), torso=(9, 0, 20), shoulder=12, right_foot=(-0.105, -0.480), left_arm=(28, 34, 25))
        hit = guard.vary(sword=(-0.080, -1.270, 1.140), blade=(0.03, -1.0, 0.02), edge=(0, 0, -1), slant=48, elbow=(-0.45, 0.20, -0.85), hips=(0, -0.400, -0.225), hips_turn=(8, 0, 24), torso=(12, 0, 22), shoulder=14, right_foot=(-0.105, -0.820), heels=(0, 16), left_arm=(36, 42, 12))
        super().__init__("lunge", [(6, coil), (10, extend), (14, hit), (18, hit), (34, guard)], {"hit": [11, 18]})


class Feint(FightMove):
    def __init__(self):
        guard = Stance()
        fake = guard.vary(sword=(-0.130, -0.670, 1.450), blade=(0.05, -0.99, 0.10), edge=(0, -0.10, -0.99), slant=42, hips=(0, -0.060, -0.060), torso=(6, 0, 14), shoulder=8, right_foot=(-0.105, -0.270))
        slip = guard.vary(sword=(-0.200, -0.440, 1.170), blade=(0.28, -0.92, -0.26), edge=(0.10, 0.26, -0.96), slant=36, hips=(0, 0.010, -0.085), torso=(4, 0, -6), right_foot=(-0.105, -0.270))
        hit = guard.vary(sword=(-0.060, -0.950, 1.200), blade=(-0.04, -1.0, -0.22), edge=(0, 0.22, -1.0), slant=48, elbow=(-0.45, 0.20, -0.85), hips=(0, -0.180, -0.110), torso=(11, 0, 26), shoulder=14, right_foot=(-0.105, -0.480), left_arm=(18, 26, 35))
        recover = hit.blend(guard, 0.5).vary(slant=14)
        super().__init__("feint", [(7, fake), (12, slip), (18, hit), (20, hit), (25, recover), (32, guard)], {"feint": [4, 9], "hit": [16, 20]})


class Block(FightMove):
    def __init__(self):
        guard = Stance()
        raised = guard.vary(sword=(-0.300, -0.470, 1.500), blade=(1.0, -0.08, 0.10), edge=(0.0, -0.30, 0.95), slant=8, elbow=(-0.80, 0.15, -0.60), hips=(0, -0.030, -0.090), hips_turn=(3, 0, 6), torso=(3, 0, 0), left_arm=(-60, 12, 60), support=1)
        struck = raised.vary(sword=(-0.295, -0.400, 1.440), hips=(0, 0.030, -0.130), torso=(-3, 0, 0))
        super().__init__("block", [(6, raised), (8, raised), (10, struck), (14, raised), (17, raised), (27, guard)], {"block": [5, 17]})


class Riposte(FightMove):
    def __init__(self):
        guard = Stance()
        parry = guard.vary(sword=(0.030, -0.440, 1.220), blade=(0.20, -0.52, 0.83), edge=(0.75, -0.50, -0.45), slant=14, elbow=(-0.70, 0.10, -0.70), hips=(0, 0.015, -0.070), torso=(3, 0, 20))
        turn = guard.vary(sword=(-0.020, -0.440, 1.290), blade=(0.16, -0.94, 0.30), edge=(0.20, -0.28, -0.94), slant=32, hips=(0, 0.000, -0.080), torso=(4, 0, 4))
        hit = guard.vary(sword=(-0.080, -1.000, 1.320), blade=(0.02, -1.0, 0.00), edge=(0, 0, -1), slant=48, elbow=(-0.45, 0.20, -0.85), hips=(0, -0.180, -0.100), torso=(11, 0, 26), shoulder=14, right_foot=(-0.105, -0.470), left_arm=(18, 26, 35))
        super().__init__("riposte", [(5, parry), (7, parry), (10, turn), (15, hit), (17, hit), (29, guard)], {"parry": [2, 8], "hit": [13, 17]})


class Dodge(FightMove):
    def __init__(self, name, travel, leading_foot, lean):
        guard = self.create_guard()
        arrived = guard.moved(travel)
        trailing_foot = "left_foot" if leading_foot == "right_foot" else "right_foot"
        crouch = guard.moved((travel[0] * 0.55, travel[1] * 0.60))
        x, y, _ = crouch["hips"]
        hand_x, hand_y, hand_z = crouch["sword"]
        middle = crouch.vary(hips=(x, y, -0.215), sword=(hand_x, hand_y + self.hand_pull(), hand_z - 0.120), torso=(14, lean, 4), left_arm=(-6, 30, 60), **{leading_foot: arrived[leading_foot], trailing_foot: guard.moved((0, travel[1] * 0.22))[trailing_foot]})
        x, y, _ = arrived["hips"]
        landed = arrived.vary(hips=(x, y, -0.110), torso=(8, -lean * 0.3, 6))
        super().__init__(name, [(7, middle), (13, landed), (19, arrived)], {"evade": [3, 12]}, travel, (1, 13))

    def hand_pull(self):
        return 0.05


class DrawSword(Motion):
    def __init__(self, blade_length, girth):
        super().__init__("draw", 48, False)
        self.blade_length = blade_length
        self.girth = girth
        self.grab = 13
        self.clear = 28
        self.events = {"sword_to_hand": self.grab}
        self.idle = Idle()
        self.guard = Stance()
        self.neutral = Stance(
            hips=(0, 0, 0), hips_turn=(0, 0, 0), torso=(0.8, 0, 0), right_foot=(-0.130, 0.025), left_foot=(0.130, 0.025), foot_yaw=(0, 0),
            left_arm=(-0.3, 0, 1.8), slant=0,
        )
        self.marks = [0, self.grab, self.clear, 38, self.frames]
        self.torso_bend = [0, 5 + 60 * girth, -2, 0, 0]
        self.torso_twist = [0, 16 + 140 * girth, -6, -4, 0]
        self.sheath_yaw = [0, -26, -26, -6, 0]
        self.sheath_pitch = [0, 0, 0, 0, 0]
        self.sheath_roll = [0, 62, 62, 10, 0]
        self.sheath_shift = Vector((0.2, -1.0, 0.5)) * girth
        self.reach_pole = Vector((-0.75, 0.10, -0.60)) + Vector((0.0, -9.0, 5.0)) * girth
        self.pull_pole = Vector((-0.90, 0.15, -0.35)) + Vector((0.0, -5.0, 2.0)) * girth
        self.swing = grip_frame((-0.30, -0.50, 1.50), (0.72, -0.62, -0.15), (-0.55, -0.75, 0.30))

    def apply(self, pose, frame):
        marks = self.marks
        self.idle.apply(pose, 0)
        stance = self.neutral.blend(self.guard, ease((frame - 30) / 16))
        torso = (key(marks, self.torso_bend, frame), key(marks, [0, 0, 9, 3, 0], frame), key(marks, self.torso_twist, frame))
        gaze = (key(marks, [0, 10, 4, 0, 0], frame), key(marks, [0, 14, 6, 0, 0], frame))
        lifts = [0.05 * math.sin(math.pi * np.clip((frame - start) / 8, 0, 1)) for start in (38, 30)]
        stance = self.step_feet(stance, frame)
        pose.rotate("clavicle.R", roll=key(marks, [0, 0, 20, 5, 0], frame), yaw=key(marks, [0, 14, 6, 2, 0], frame))
        stance.pose_body(pose, torso=torso, gaze=gaze, lifts=lifts)
        self.pose_sheath(pose, frame)
        pose.solve()
        scabbard = pose.matrix("scabbard")
        self.move_right_hand(pose, frame, scabbard)
        self.move_left_hand(pose, frame, scabbard)
        pose.solve()

    def step_feet(self, stance, frame):
        right, left = ease((frame - 38) / 8), ease((frame - 30) / 8)
        feet = {name: np.asarray(self.neutral[name]) * (1 - amount) + np.asarray(self.guard[name]) * amount for name, amount in (("right_foot", right), ("left_foot", left))}
        return stance.vary(**feet, foot_yaw=(self.guard["foot_yaw"][0] * right, self.guard["foot_yaw"][1] * left))

    def pose_sheath(self, pose, frame):
        marks = self.marks
        rest = pose.rest["scabbard"]
        axis = (rest.to_3x3() @ Vector((0, 1, 0))).normalized()
        yaw = key(marks, self.sheath_yaw, frame)
        slide = key(marks, [0, 0.0, 0.085, 0.02, 0], frame)
        pitch = 2.0 * ease((frame - 30) / 16) + key(marks, self.sheath_pitch, frame)
        turn = Matrix.Rotation(math.radians(yaw), 4, "Z") @ Matrix.Rotation(math.radians(pitch), 4, "X")
        present = self.sheath_shift * key(marks, [0, 1, 0.6, 0, 0], frame)
        pose.set_local("sheath", turn, (turn.to_3x3() @ axis) * slide + present)
        pose.rotate_about("scabbard", axis, key(marks, self.sheath_roll, frame))

    def move_right_hand(self, pose, frame, scabbard):
        blade = (scabbard.to_3x3() @ Vector((0, 1, 0))).normalized()
        grasp = ease((frame - self.grab + 5) / 5)
        pose.curl("R", 10 + 64 * grasp, 14 + 74 * grasp, 4 + 30 * grasp)
        slant = 0.0
        if frame <= self.grab:
            self.reach_hilt(pose, scabbard, ease(frame / self.grab))
            return
        if frame <= self.clear:
            amount = ease((frame - self.grab) / (self.clear - self.grab))
            target = scabbard.copy()
            target.translation -= blade * self.blade_length * amount
            pole = self.reach_pole.lerp(self.pull_pole, amount)
        else:
            amount = ease((frame - self.clear) / (self.frames - self.clear))
            start = self.drawn_frame(pose)
            finish = self.guard.grip()
            target = blend_frames(blend_frames(start, self.swing, amount), blend_frames(self.swing, finish, amount), amount)
            pole = self.pull_pole.lerp(Vector(self.guard["elbow"]), amount)
            slant = self.guard["slant"][0] * amount
        pose.place_grip("R", target, pole, slant)

    def reach_hilt(self, pose, scabbard, amount):
        target = blend_frames(pose.matrix("grip.R"), scabbard, amount)
        target.translation += Vector((-0.02, -0.13 - 1.6 * self.girth, 0.02)) * math.sin(math.pi * amount)
        pose.place_grip("R", target, self.elbow_direction(pose, "R").lerp(self.reach_pole, amount))

    def elbow_direction(self, pose, side):
        shoulder, elbow, wrist = (pose.point(f"{bone}.{side}") for bone in ("upper_arm", "forearm", "hand"))
        along = (wrist - shoulder).normalized()
        offset = elbow - shoulder
        return (offset - along * offset.dot(along)).normalized()

    def drawn_frame(self, pose):
        if not hasattr(self, "cleared"):
            probe = Pose(pose.skeleton)
            self.apply(probe, self.clear)
            self.cleared = probe.matrix("grip.R")
        return self.cleared

    def move_left_hand(self, pose, frame, scabbard):
        amount = ease(frame / (self.grab - 2)) * (1 - ease((frame - self.clear) / (self.frames - 3 - self.clear)))
        settle = ease((frame - self.clear) / (self.frames - self.clear))
        relaxed = (10 + 16 * settle, 14 + 18 * settle, 4 + 6 * settle)
        pose.curl("L", *(a + (b - a) * amount for a, b in zip(relaxed, (58, 70, 28))))
        if amount <= 0:
            return
        self.hold_sheath(pose, scabbard, amount)

    def hold_sheath(self, pose, scabbard, amount):
        axis = (scabbard.to_3x3() @ Vector((0, 1, 0))).normalized()
        knuckles = (-axis).cross(Vector((-1, 0, 0)))
        on_sheath = grip_frame(scabbard.translation + axis * 0.055, -axis, knuckles)
        target = blend_frames(pose.matrix("grip.L"), on_sheath, amount)
        pose.place_grip("L", target, self.elbow_direction(pose, "L").lerp(Vector((0.5, 0.85, 0.0)), amount))


class SheatheSword(Motion):
    def __init__(self, draw):
        super().__init__("sheathe", draw.frames, False)
        self.draw = draw
        self.events = {"sword_to_sheath": draw.frames - draw.grab}

    def apply(self, pose, frame):
        self.draw.apply(pose, self.frames - frame)


def dodges(kind):
    return [kind("dodge_left", (0.70, 0.0), "left_foot", 9), kind("dodge_right", (-0.70, 0.0), "right_foot", -9), kind("dodge_back", (0.0, 0.75), "left_foot", 0)]


def fight_moves():
    return [Thrust(), Cut(), Lunge(), Feint(), Block(), Riposte(), *dodges(Dodge)]
