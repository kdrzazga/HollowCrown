import math

import numpy as np
from mathutils import Matrix, Vector

from common.modelling.motions import Idle, Motion, Run, Walk, blend_frames, ease, grip_frame, key
from common.modelling.swordplay import Armed, FightMove, Stance
from common.modelling.weapons import Crossbow


def crossbow_frame(position, barrel, up):
    barrel = Vector(barrel).normalized()
    up = Vector(up)
    up = (up - barrel * up.dot(barrel)).normalized()
    return grip_frame(position, *(Vector(axis) for axis in Crossbow.handle_axes(np.array(barrel), np.array(up))))


def on_crossbow(frame, along, height, aside=0.0):
    barrel, up, side = crossbow_axes(frame)
    return frame.translation + barrel * along + up * height + side * aside


def crossbow_axes(frame):
    lean = math.radians(58)
    axes = frame.to_3x3()
    axis, knuckles = axes.col[1].normalized(), axes.col[2].normalized()
    barrel = axis * math.cos(lean) + knuckles * math.sin(lean)
    up = axis * math.sin(lean) - knuckles * math.cos(lean)
    return barrel, up, barrel.cross(up)


def supporting_grip(frame):
    barrel, up, _ = crossbow_axes(frame)
    return grip_frame(on_crossbow(frame, 0.200, 0.018), barrel, up)


class CrossbowStance(Stance):
    def extra_values(self):
        return {
            "sword": (-0.165, -0.265, 1.205), "blade": (0.30, -0.93, 0.10), "edge": (-0.05, 0.10, 1.0), "elbow": (-0.62, 0.42, -0.70),
            "hips": (0.0, 0.010, -0.050), "hips_turn": (3.0, 0.0, -20.0), "torso": (5.0, 0.0, -8.0),
            "right_foot": (-0.130, 0.215), "left_foot": (0.105, -0.190), "foot_yaw": (-34.0, 6.0), "support": (1.0,),
            "left_fist": (0.0, -0.45, 1.20), "left_axis": (0.3, -0.9, 0.1), "left_elbow": (0.55, 0.20, -0.80), "left_grasp": (0.75,),
        }

    def anchors(self):
        return *super().anchors(), "left_fist"

    def grip(self):
        return crossbow_frame(self["sword"], self["blade"], self["edge"])

    def left_on_crossbow(self, along, height, across):
        frame = self.grip()
        barrel, up, side = crossbow_axes(frame)
        axis = {"string": side * 0.95 + up * 0.30, "bolt": barrel}[across]
        return {"left_fist": tuple(on_crossbow(frame, along, height)), "left_axis": tuple(axis), "support": 0}

    def pose_sword(self, pose):
        pose.rotate("clavicle.R", roll=self["shoulder_lift"][0], yaw=self["shoulder"][0])
        pose.curl("R", 66, 78, 30)
        pose.solve()
        frame = self.grip()
        pose.wrap_grip("R", frame, Vector(self["elbow"]))
        support, grasp = self["support"][0], self["left_grasp"][0]
        free = grip_frame(self["left_fist"], self["left_axis"], (0, -0.3, 0.9))
        pose.curl("L", 12 + 62 * grasp, 16 + 70 * grasp, 6 + 26 * grasp)
        pose.wrap_grip("L", blend_frames(free, supporting_grip(frame), support), Vector(self["left_elbow"]))
        pose.solve()


class CrossbowHold:
    def apply(self, pose):
        stance = CrossbowStance()
        pose.curl("R", 66, 78, 30)
        pose.curl("L", 50, 58, 22)
        chest = pose.delta["chest"]
        frame = chest @ crossbow_frame((-0.205, -0.245, 1.185), (0.62, -0.62, 0.42), (-0.15, 0.40, 0.90))
        pose.wrap_grip("R", frame, Vector(stance["elbow"]))
        pose.wrap_grip("L", supporting_grip(frame), Vector(stance["left_elbow"]))
        pose.solve()


class CrossbowReady(Motion):
    def __init__(self):
        super().__init__("idle_crossbow", 90, True)

    def apply(self, pose, frame):
        breath = math.sin(frame / self.frames * 2 * math.pi)
        ready = CrossbowStance()
        stance = ready.vary(hips=np.add(ready["hips"], (0, 0, -0.007 * breath)), sword=np.add(ready["sword"], (0, 0.004 * breath, -0.009 * breath)))
        stance.pose_body(pose, torso=(1.1 * breath, 0, 0))
        pose.rotate("sheath", pitch=1.5 + 0.5 * breath)
        stance.pose_sword(pose)


class CrossbowMove(FightMove):
    def create_guard(self):
        return CrossbowStance()


class Shoot(CrossbowMove):
    def __init__(self):
        ready = self.create_guard()
        aimed = ready.vary(sword=(-0.085, -0.335, 1.500), blade=(0.01, -1.0, 0.0), edge=(0.0, 0.0, 1.0), elbow=(-0.80, 0.20, -0.55), hips_turn=(2, 0, -26), torso=(5, 2, -14), upper_torso=(2, 2, -4), gaze=(7, -2), shoulder_lift=8)
        kicked = aimed.vary(sword=(-0.085, -0.312, 1.512), blade=(0.01, -1.0, 0.055), torso=(3, 2, -17))
        super().__init__("shoot", [(10, aimed), (17, aimed), (19, kicked), (24, aimed), (38, ready)], {"shot": [17, 18]})
        self.events = {"bolt_released": 17}


class Reload(CrossbowMove):
    def __init__(self):
        ready = self.create_guard()
        braced = ready.vary(sword=(-0.190, -0.250, 1.170), blade=(0.73, -0.67, 0.15), edge=(0.37, 0.70, 0.62), torso=(12, 0, -4), gaze=(26, 6))
        at_string = braced.vary(**braced.left_on_crossbow(0.272, 0.096, "string"), left_grasp=0.75, left_elbow=(0.80, 0.10, -0.50))
        pulled = braced.vary(**braced.left_on_crossbow(0.100, 0.096, "string"), left_grasp=1.0, left_elbow=(0.90, 0.35, -0.25), torso=(7, 0, 4), hips=(0, 0.030, -0.062))
        at_case = braced.vary(left_fist=(-0.112, -0.232, 1.062), left_axis=(0.21, -0.48, 0.84), support=0, left_grasp=0.7, left_elbow=(0.85, 0.25, -0.45), gaze=(34, -4))
        laid = braced.vary(**braced.left_on_crossbow(0.175, 0.098, "bolt"), left_grasp=0.6, left_elbow=(0.75, 0.15, -0.60))
        seated = braced.vary(**braced.left_on_crossbow(0.150, 0.098, "bolt"), left_grasp=0.3, left_elbow=(0.75, 0.15, -0.60))
        super().__init__("reload", [(9, at_string), (13, at_string), (25, pulled), (28, pulled), (37, at_case), (40, at_case), (52, laid), (56, seated), (65, braced), (75, ready)], {"reload": [0, 56]})
        self.events = {"string_drawn": 25, "bolt_to_hand": 39, "bolt_loaded": 56}


class TakeCrossbow(Motion):
    def __init__(self):
        super().__init__("take_crossbow", 44, False)
        self.grab = 14
        self.events = {"crossbow_to_hand": self.grab}
        self.idle = Idle()
        self.ready = CrossbowStance()
        self.neutral = self.ready.vary(hips=(0, 0, 0), hips_turn=(0, 0, 0), torso=(0.8, 0, 0), right_foot=(-0.130, 0.025), left_foot=(0.130, 0.025), foot_yaw=(0, 0), left_arm=(-0.3, 0, 1.8))
        self.reach_pole = Vector((-0.62, -0.42, 0.66))
        self.carry_pole = Vector((-0.97, 0.16, 1.50))
        self.over_shoulder = crossbow_frame((-0.647, 0.062, 1.542), (-0.08, -0.71, -0.67), (1.91, 0.61, -2.53))

    def apply(self, pose, frame):
        marks = [0, self.grab, 26, self.frames]
        self.idle.apply(pose, 0)
        settle = ease((frame - 20) / 22)
        stance = self.neutral.blend(self.ready, settle)
        bend = (key(marks, [0, 7, 3, 0], frame), key(marks, [0, 3, 1, 0], frame), key(marks, [0, -16, -10, 0], frame))
        pose.rotate("clavicle.R", roll=key(marks, [0, 20, 14, 0], frame), yaw=key(marks, [0, -12, -4, 0], frame))
        lifts = [0.05 * math.sin(math.pi * np.clip((frame - start) / 9, 0, 1)) for start in (31, 22)]
        stance.pose_body(pose, torso=bend, gaze=(key(marks, [0, 6, 2, 0], frame), key(marks, [0, -22, -8, 0], frame)), lifts=lifts)
        grasp = ease((frame - self.grab + 6) / 6)
        pose.curl("R", 10 + 56 * grasp, 14 + 64 * grasp, 4 + 26 * grasp)
        left = ease((frame - 24) / 16)
        pose.curl("L", 10 + 40 * left, 14 + 44 * left, 4 + 18 * left)
        pose.solve()
        held = self.move_right_hand(pose, frame)
        grip, slant = pose.natural_grip("L", supporting_grip(held), Vector(self.ready["left_elbow"]))
        self.restore(pose, "L")
        if left:
            pose.approach_grip("L", grip, Vector(self.ready["left_elbow"]), slant, left, (0.03, -0.06, 0))
        pose.solve()

    def restore(self, pose, side):
        for bone in ("upper_arm", "forearm", "hand", "grip"):
            pose.fixed.pop(f"{bone}.{side}", None)
        pose.solve()

    def move_right_hand(self, pose, frame):
        stowed = pose.matrix("crossbow")
        if frame <= self.grab:
            amount = ease(frame / self.grab)
            grip, slant = pose.natural_grip("R", stowed, self.reach_pole)
            self.restore(pose, "R")
            if amount:
                pose.approach_grip("R", grip, self.reach_pole, slant, amount, (-0.16, -0.10, 0.05))
            return stowed
        amount = ease((frame - self.grab) / (self.frames - self.grab))
        finish = self.ready.grip()
        held = blend_frames(blend_frames(stowed, self.over_shoulder, amount), blend_frames(self.over_shoulder, finish, amount), amount)
        pose.wrap_grip("R", held, self.carried_elbow(amount))
        return held

    def carried_elbow(self, amount):
        return self.reach_pole.lerp(self.carry_pole, amount).lerp(self.carry_pole.lerp(Vector(self.ready["elbow"]), amount), amount)


class StowCrossbow(Motion):
    def __init__(self, take):
        super().__init__("stow_crossbow", take.frames, False)
        self.take = take
        self.events = {"crossbow_to_back": take.frames - take.grab}

    def apply(self, pose, frame):
        self.take.apply(pose, self.frames - frame)


def crossbow_motions():
    take = TakeCrossbow()
    return [CrossbowReady(), Armed(Walk(), CrossbowHold(), "walk_crossbow"), Armed(Run(), CrossbowHold(), "run_crossbow"), take, StowCrossbow(take), Shoot(), Reload()]
