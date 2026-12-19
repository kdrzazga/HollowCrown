import math

import numpy as np
from mathutils import Matrix, Vector

from common.modelling.motions import Motion, ease
from common.modelling.sculpting import monotone_curve


class HoundStance:
    def __init__(self, **changes):
        self.values = {
            "body": (0.0, 0.0, 0.0), "hips": (0.0, 0.0, 0.0), "spine": (0.0, 0.0, 0.0), "chest": (0.0, 0.0, 0.0),
            "neck": (0.0, 0.0, 0.0), "head": (0.0, 0.0, 0.0), "jaw": (2.0,), "ears": (0.0,), "tail": (0.0, 0.0),
            "front.L": (0.0, 0.0, 0.0), "front.R": (0.0, 0.0, 0.0), "hind.L": (0.0, 0.0, 0.0), "hind.R": (0.0, 0.0, 0.0),
        } | changes

    def vary(self, **changes):
        return HoundStance(**{**self.values, **changes})

    def paws(self, front, hind):
        return self.vary(**{"front.L": front, "front.R": front, "hind.L": hind, "hind.R": hind})

    def pose(self, pose):
        values = self.values
        pitch, roll, yaw = values["hips"]
        pose.rotate("hips", pitch=pitch, roll=roll, yaw=yaw, shift=values["body"])
        for bone in ("spine", "chest", "neck", "head"):
            pitch, roll, yaw = values[bone]
            pose.rotate(bone, pitch=pitch, roll=roll, yaw=yaw)
        pose.rotate("jaw", pitch=values["jaw"][0])
        for label, sign in (("L", 1), ("R", -1)):
            pose.rotate(f"ear.{label}", pitch=-values["ears"][0], yaw=sign * values["ears"][0] * 0.5)
        lift, wag = values["tail"]
        for index in range(1, 4):
            pose.rotate(f"tail{index}", pitch=lift / 3, yaw=wag / 3)
        pose.solve()
        for label in "LR":
            self.place_front(pose, label, *values[f"front.{label}"])
            self.place_hind(pose, label, *values[f"hind.{label}"])
        pose.solve()

    def place_front(self, pose, label, along, height, bend):
        wrist = pose.heads[f"paw_front.{label}"]
        toe = Vector((wrist.x, wrist.y - 0.045, 0.0))
        self.plant(pose, (f"upper_front.{label}", f"lower_front.{label}", f"paw_front.{label}"), toe, (along, height, bend), (0, 1, 0))

    def place_hind(self, pose, label, along, height, bend):
        paw = pose.heads[f"paw_hind.{label}"]
        toe = Vector((paw.x, paw.y - 0.055, 0.0))
        self.plant(pose, (f"thigh.{label}", f"shin.{label}", f"hock.{label}"), toe, (along, height, bend), (0, -1, 0))

    def plant(self, pose, bones, toe, step, pole):
        upper, lower, end = bones
        along, height, bend = step
        turn = Matrix.Rotation(math.radians(bend), 3, "X")
        target = toe + Vector((0, along, height)) + turn @ (pose.heads[end] - toe)
        reached = pose.reach(upper, lower, end, target, pose.delta["hips"].to_3x3() @ Vector(pole), pole)
        pose.fixed[end] = Matrix.Translation(reached) @ turn.to_4x4() @ Matrix.Translation(-pose.heads[end])


class HoundIdle(Motion):
    def __init__(self):
        super().__init__("idle", 120, True)

    def apply(self, pose, frame):
        phase = frame / self.frames * 2 * math.pi
        breath = math.sin(phase * 4)
        HoundStance(
            body=(0, 0, 0.002 * breath), chest=(0.5 * breath, 0, 0), neck=(2 + 1.5 * math.sin(phase), 0, 7 * math.sin(phase)), head=(1.5 * math.sin(phase + 1), 3 * math.sin(phase), 7 * math.sin(phase)),
            jaw=(9 + 2.5 * breath,), ears=(3 * math.sin(phase * 3),), tail=(0, 16 * math.sin(phase * 3)),
        ).pose(pose)


class HoundGuard(Motion):
    def __init__(self):
        super().__init__("idle_armed", 60, True)

    def apply(self, pose, frame):
        phase = frame / self.frames * 2 * math.pi
        breath, tremble = math.sin(phase * 2), math.sin(phase * 15)
        stance = hound_guard()
        side, along, height = stance.values["body"]
        pitch, roll, yaw = stance.values["head"]
        stance.vary(
            body=(side, along, height + 0.003 * breath), head=(pitch, roll, yaw + 2 * math.sin(phase)), jaw=(13 + 1.5 * breath + 1.2 * tremble,), tail=(34, 4 * math.sin(phase)),
        ).pose(pose)


class HoundGait(Motion):
    def __init__(self, name, frames, stride, stance, offsets):
        super().__init__(name, frames, True)
        self.stride = stride
        self.stance = stance
        self.offsets = offsets
        self.lift = 0.070
        self.bob, self.arch = 0.010, 0.0
        self.carriage = HoundStance()
        self.speed = stride / (stance * frames / self.fps)

    def paw(self, phase):
        phase %= 1.0
        if phase < self.stance:
            progress = phase / self.stance
            return -self.stride / 2 + self.stride * progress, 0.0, 26 * ease((progress - 0.75) / 0.25)
        swing = (phase - self.stance) / (1 - self.stance)
        ground = self.stride / self.stance * (1 - self.stance)
        start, finish = self.stride / 2, -self.stride / 2
        square, cube = swing * swing, swing**3
        along = (2 * cube - 3 * square + 1) * start + (cube - 2 * square + swing) * ground + (3 * square - 2 * cube) * finish + (cube - square) * ground
        return along, self.lift * math.sin(math.pi * swing) ** 1.3, 26 * (1 - ease(swing)) + 44 * math.sin(math.pi * swing)

    def apply(self, pose, frame):
        phase = frame / self.frames
        turn = 2 * math.pi * phase
        carriage = self.carriage.values
        legs = {name: self.paw(phase + offset) for name, offset in self.offsets.items()}
        arch, stride, nod = self.arch * math.sin(turn), math.cos(turn), math.cos(2 * turn)
        self.carriage.vary(
            body=(0.008 * math.sin(turn), 0, carriage["body"][2] + self.bob * nod), hips=(-arch, 1.5 * math.sin(turn), 3 * stride), spine=(arch * 1.1, 0, -3 * stride),
            chest=(arch * 0.6, -1.5 * math.sin(turn), -3 * stride), neck=(carriage["neck"][0] - arch * 0.5 + 2 * nod, 0, 2 * stride), head=(carriage["head"][0] - 2 * nod, 0, 1.5 * stride),
            jaw=(10 + 3 * math.sin(2 * turn),), ears=(carriage["ears"][0] + 5 * math.sin(2 * turn),), tail=(carriage["tail"][0] + 4 * math.sin(2 * turn), 9 * math.sin(turn)), **legs,
        ).pose(pose)


def hound_walk():
    return HoundGait("walk", 26, 0.40, 0.62, {"front.L": 0.25, "hind.L": 0.0, "front.R": 0.75, "hind.R": 0.5})


def hound_run():
    gallop = HoundGait("run", 14, 0.46, 0.34, {"front.L": 0.06, "front.R": 0.94, "hind.L": 0.56, "hind.R": 0.44})
    gallop.lift, gallop.bob, gallop.arch = 0.130, 0.022, 9.0
    gallop.carriage = HoundStance(body=(0, 0, -0.020), neck=(16, 0, 0), head=(-12, 0, 0), ears=(26,), tail=(38, 0))
    return gallop


def hound_guard():
    paws = {"front.L": (-0.035, 0, 0), "front.R": (0.030, 0, 0), "hind.L": (0.030, 0, 0), "hind.R": (-0.010, 0, 0)}
    return HoundStance(body=(0, 0.020, -0.045), chest=(4, 0, 0), neck=(26, 0, 0), head=(-18, 0, 0), jaw=(13,), ears=(34,), tail=(34, 0), **paws)


class HoundMove(Motion):
    def __init__(self, name, keys, last, windows, travel=(0.0, 0.0), travel_frames=(0, 1)):
        super().__init__(name, last, False)
        self.guard = hound_guard()
        self.keys = [(0, self.guard), (1, self.guard), *keys, (last - 1, self.guard), (last, self.guard)]
        self.windows = windows
        self.travel = travel
        self.travel_frames = travel_frames

    def describe(self):
        details = super().describe() | {"windows": self.windows}
        if any(self.travel):
            details |= {"travel": list(self.travel), "travel_frames": list(self.travel_frames)}
        return details

    def apply(self, pose, frame):
        frames = [at for at, _ in self.keys]
        blended = {}
        for name in self.guard.values:
            table = np.array([stance.values[name] for _, stance in self.keys], float)
            blended[name] = tuple(float(monotone_curve(frames, column, np.array(float(frame)))) for column in table.T)
        HoundStance(**blended).pose(pose)


def bark():
    guard = hound_guard()
    drawn = guard.vary(body=(0, 0.045, -0.030), chest=(-2, 0, 0), neck=(8, 0, 0), head=(-8, 0, 0), jaw=(6,))
    voiced = guard.vary(body=(0, -0.020, -0.022), chest=(-6, 0, 0), neck=(2, 0, 0), head=(-22, 0, 0), jaw=(38,), ears=(16,), tail=(46, 0))
    keys = [(6, drawn), (9, voiced), (13, drawn), (17, drawn), (20, voiced), (24, drawn), (30, drawn), (33, voiced), (38, drawn)]
    return HoundMove("bark", keys, 48, {"bark": [9, 33]})


def bite():
    guard = hound_guard()
    paws = {"front.L": (-0.200, 0, 0), "front.R": (-0.060, 0, 0), "hind.L": (0.030, 0, 22), "hind.R": (-0.010, 0, 14)}
    coiled = guard.vary(body=(0, 0.085, -0.085), chest=(0, 0, 0), neck=(14, 0, 0), head=(-12, 0, 0), jaw=(8,), ears=(40,))
    lunging = guard.vary(body=(0, -0.170, -0.020), hips=(-4, 0, 0), chest=(-5, 0, 0), neck=(16, 0, 0), head=(-20, 0, 8), jaw=(40,), ears=(44,), **paws)
    snapped = lunging.vary(body=(0, -0.185, -0.030), neck=(22, 0, 0), head=(-12, 0, -8), jaw=(1,))
    return HoundMove("bite", [(7, coiled), (11, lunging), (13, snapped), (17, snapped)], 32, {"hit": [10, 14]})


def maul():
    guard = hound_guard()
    paws = {"front.L": (-0.190, 0, 0), "front.R": (-0.060, 0, 0), "hind.L": (0.030, 0, 20), "hind.R": (-0.010, 0, 12)}
    coiled = guard.vary(body=(0, 0.060, -0.080), neck=(18, 0, 0), head=(-14, 0, 0), jaw=(8,), ears=(40,))
    open_jaws = guard.vary(body=(0, -0.150, -0.030), chest=(-4, 0, 0), neck=(18, 0, 0), head=(-18, 0, 0), jaw=(40,), ears=(44,), **paws)
    gripped = open_jaws.vary(jaw=(7,), neck=(24, 0, 0), head=(-12, 0, 0), body=(0, -0.130, -0.060))
    left = gripped.vary(chest=(-4, 6, 8), neck=(22, 8, 18), head=(-12, 18, 22), body=(0.012, -0.110, -0.070))
    right = gripped.vary(chest=(-4, -6, -8), neck=(22, -8, -18), head=(-12, -18, -22), body=(-0.012, -0.100, -0.070))
    tugged = gripped.vary(body=(0, 0.010, -0.095), neck=(10, 0, 0), jaw=(12,))
    return HoundMove("maul", [(7, coiled), (11, open_jaws), (13, gripped), (17, left), (21, right), (25, left), (29, right), (36, tugged)], 48, {"hit": [11, 30]})


def pounce():
    guard = hound_guard()
    airborne = {"front.L": (-0.290, 0.560, 50), "front.R": (-0.230, 0.500, 56), "hind.L": (0.120, 0.060, 60), "hind.R": (0.150, 0.040, 60)}
    striking = {"front.L": (-0.380, 0.480, 24), "front.R": (-0.320, 0.420, 24), "hind.L": (-0.040, 0.0, 12), "hind.R": (0.010, 0.0, 14)}
    crouched = guard.paws((0.0, 0, 0), (-0.040, 0, 0)).vary(body=(0, 0.110, -0.155), hips=(3, 0, 0), neck=(16, 0, 0), head=(-12, 0, 0), jaw=(10,), ears=(44,), tail=(10, 0))
    leaping = guard.vary(body=(0, -0.080, 0.165), hips=(-26, 0, 0), spine=(-4, 0, 0), chest=(-2, 0, 0), neck=(26, 0, 0), head=(-4, 0, 0), jaw=(40,), ears=(40,), tail=(30, 0), **airborne)
    clawing = leaping.vary(body=(0, -0.130, 0.080), hips=(-24, 0, 0), neck=(34, 0, 0), jaw=(6,), **striking)
    landing = guard.paws((-0.060, 0, 0), (0.0, 0, 0)).vary(body=(0, -0.010, -0.115), chest=(5, 0, 0), neck=(12, 0, 0))
    return HoundMove("pounce", [(9, crouched), (12, crouched), (17, leaping), (22, clawing), (29, landing)], 42, {"hit": [17, 23]}, (0.0, -0.45), (11, 24))


def recoil():
    guard = hound_guard()
    paws = {"front.L": (0.060, 0.090, 40), "front.R": (0.080, 0.070, 40), "hind.L": (0.060, 0.030, 20), "hind.R": (0.040, 0.030, 20)}
    sprung = guard.vary(body=(0, 0.060, 0.030), hips=(6, 0, 0), chest=(-8, 0, 0), neck=(-4, 0, 0), head=(6, 0, 0), jaw=(16,), ears=(46,), **paws)
    landed = guard.vary(body=(0, 0.060, -0.110), chest=(6, 0, 0), neck=(20, 0, 0))
    return HoundMove("dodge_back", [(5, sprung), (10, landed)], 22, {"evade": [3, 11]}, (0.0, 0.55), (1, 10))


def hound_motions():
    return [HoundIdle(), hound_walk(), hound_run(), HoundGuard(), bark(), bite(), maul(), pounce(), recoil()]
