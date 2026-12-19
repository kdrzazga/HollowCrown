import math

import numpy as np
from mathutils import Matrix, Quaternion, Vector

from common.modelling.gestures import Attitude, Gesture, Standing
from common.modelling.motions import Run, Walk, blend_frames, ease, grip_frame

SEAL_HOOK = (0.196, -0.046, 1.004)
SEAL_OUTWARD = (0.970, -0.243, 0.0)
PASS_HOLD = (0.094, -0.139, 1.352)
PASS_AXIS = (-0.20, -0.10, 1.0)
PASS_KNUCKLES = (1.0, 0.42, 0.0)


class SealRing:
    def __init__(self, skeleton):
        self.hook = Vector(SEAL_HOOK)
        self.outward = Vector(SEAL_OUTWARD).normalized()
        self.tangent = Vector((-self.outward.y, self.outward.x, 0))
        self.length = 0.11
        self.gravity = 9.8
        self.damping = 3.2
        self.substeps = 10
        self.warmup_cycles = 4
        self.clearance = 0.012
        self.bone = "seals"
        skeleton.add_bone(self.bone, self.hook, self.hook - Vector((0, 0, self.length)), "hips")

    def anchor(self, pose):
        held = pose.openings.get("seals", 0.0)
        grip = pose.matrix("grip.L")
        resting = pose.delta["hips"] @ self.hook
        bar = grip.to_3x3().col[1]
        turn = math.atan2(bar.y, bar.x) - math.atan2(self.tangent.y, self.tangent.x)
        turn = (turn + math.pi / 2) % math.pi - math.pi / 2
        return resting.lerp(grip.translation, held), turn * held, held

    def swing(self, motion, anchors):
        step = 1 / motion.fps / self.substeps
        weight = anchors[0][0] + (self.outward * self.clearance - Vector((0, 0, self.length))).normalized() * self.length
        earlier = weight.copy()
        cycles = self.warmup_cycles if motion.loops else 1
        for _ in range(cycles):
            places = [weight.copy()]
            for (start, _, held0), (finish, _, held1) in zip(anchors, anchors[1:]):
                for part in range(self.substeps):
                    share = (part + 1) / self.substeps
                    top = start.lerp(finish, share)
                    velocity = (weight - earlier) / step
                    velocity += (Vector((0, 0, -self.gravity)) - velocity * self.damping) * step
                    earlier = weight.copy()
                    weight = weight + velocity * step
                    reach = (weight - top).dot(self.outward)
                    if max(held0, held1) < 0.5 and reach < self.clearance:
                        weight += self.outward * (self.clearance - reach)
                        earlier = weight - (velocity - self.outward * velocity.dot(self.outward)) * step
                    weight = top + (weight - top).normalized() * self.length
                places.append(weight.copy())
        if motion.loops:
            drift = places[-1] - places[0]
            places = [place - drift * (index / (len(places) - 1)) for index, place in enumerate(places)]
        return places

    def apply(self, motion, poses):
        anchors = [self.anchor(pose) for pose in poses]
        for pose, (top, turn, _), place in zip(poses, anchors, self.swing(motion, anchors)):
            lean = Vector((0, 0, -1)).rotation_difference((place - top).normalized())
            rotation = lean @ Quaternion((0, 0, 1), turn)
            pose.fixed[self.bone] = Matrix.Translation(top) @ rotation.to_matrix().to_4x4() @ Matrix.Translation(-self.hook)
            pose.solve()


class TraderAttitude(Attitude):
    def extra_values(self):
        return {
            "spine": (0, 0, 0), "chest": (3, 0, -4), "neck": (2, 0, 0), "head": (-5, 4, 6),
            "left_wrist": (0.285, -0.062, 1.090), "left_elbow": (0.75, 0.80, -0.10), "left_hand": (10, 6, 0), "left_curl": (34, 40, 12),
            "right_wrist": (-0.226, -0.150, 1.112), "right_elbow": (-0.85, 0.70, -0.10), "right_hand": (14, 26, 0), "right_curl": (30, 38, 4),
            "seals": (0.0,), "pass": (0.0,),
        }

    def apply(self, pose):
        super().apply(pose)
        pose.openings["seals"] = ease(self["seals"][0])
        pose.openings["pass"] = ease(self["pass"][0])


class QuickWalk(Walk):
    def __init__(self, attitude):
        super().__init__()
        self.attitude = attitude
        self.frames = 27
        self.step_front = 0.29
        self.step_back = 0.36
        self.sway = 0.015
        self.hip_yaw = 7.0
        self.lean = 4.0
        self.arm_swing = 19.0
        self.elbow = 24.0
        self.refresh_speed()

    def apply(self, pose, frame):
        super().apply(pose, frame)
        self.attitude.place_hand(pose, "L")
        pose.solve()


class QuickRun(Run):
    def __init__(self):
        super().__init__()
        self.frames = 18
        self.step_front = 0.27
        self.step_back = 0.43
        self.lean = 15.0
        self.arm_swing = 32.0
        self.arm_spread = 9.0
        self.refresh_speed()


class CountFavours(Gesture):
    def __init__(self, calm):
        open_palm = calm.vary(
            left_wrist=(0.130, -0.300, 1.225), left_elbow=(0.80, 0.50, -0.60), left_hand=(88, -4, 0), left_curl=(8, 10, -6),
            right_wrist=(-0.110, -0.300, 1.330), right_elbow=(-0.90, 0.30, -0.35), right_hand=(-12, 10, 0), right_curl=(52, 60, 20), head=(6, 0, 2), chest=(5, 0, 0),
        )
        tapped = open_palm.vary(right_wrist=(-0.072, -0.318, 1.288), right_hand=(-12, 24, 0), left_wrist=(0.130, -0.300, 1.218), head=(9, 0, 2))
        looking = tapped.vary(head=(-5, 6, -3))
        owed = open_palm.vary(right_wrist=(-0.150, -0.430, 1.320), right_elbow=(-0.80, 0.30, -0.60), right_hand=(10, 0, 0), right_curl=(34, 44, 10), head=(-6, -6, 4), left_wrist=(0.150, -0.270, 1.200))
        super().__init__("count_favours", calm, [(12, open_palm), (17, tapped), (22, open_palm), (27, tapped), (32, open_palm), (37, tapped), (44, looking), (54, owed), (70, owed), (86, calm)])


class ShowPass(Gesture):
    def __init__(self, calm):
        self.grab, self.put_back = 15, 84
        at_chest = calm.vary(right_wrist=(-0.030, -0.215, 1.385), right_elbow=(-0.95, 0.10, -0.35), right_hand=(-10, 20, 0), right_curl=(38, 44, 14), head=(4, 0, 12))
        drawn = calm.vary(right_wrist=(-0.060, -0.300, 1.390), right_elbow=(-0.95, 0.10, -0.40), right_hand=(-6, 12, 0), right_curl=(48, 56, 20), head=(0, 0, 4))
        offered = calm.vary(right_wrist=(-0.050, -0.385, 1.415), right_elbow=(-0.95, 0.05, -0.55), right_hand=(0, 4, 0), right_curl=(48, 56, 20), head=(-5, 5, -4), chest=(5, 0, 5))
        withdrawn = offered.vary(right_wrist=(-0.130, -0.280, 1.430), right_hand=(0, 2, 0), head=(-7, -7, 2), chest=(1, 0, -5))
        super().__init__("show_pass", calm, [(12, at_chest), (18, at_chest), (27, drawn), (38, offered), (54, offered), (62, withdrawn), (70, withdrawn), (81, at_chest), (88, at_chest), (104, calm)])

    def apply(self, pose, frame):
        super().apply(pose, frame)
        rest = grip_frame(PASS_HOLD, PASS_AXIS, PASS_KNUCKLES)
        amount = ease((frame - self.grab) / 5) * ease((self.put_back + 4 - frame) / 5)
        held = blend_frames(pose.delta["chest"] @ rest, pose.matrix("grip.R"), amount)
        pose.fixed["pass"] = held @ rest.inverted()
        pose.solve()


class ShowSeals(Gesture):
    def __init__(self, calm):
        grabbed = calm.vary(left_wrist=(0.300, 0.012, 1.052), left_elbow=(0.75, 0.80, 0.00), left_hand=(0, 4, 0), left_curl=(62, 72, 28), head=(6, 0, 18))
        unhooked = grabbed.vary(seals=(1,), left_wrist=(0.300, -0.090, 1.150))
        raised = calm.vary(seals=(1,), left_wrist=(0.165, -0.350, 1.400), left_elbow=(0.85, 0.35, -0.55), left_hand=(-26, 0, 0), left_curl=(62, 72, 28), head=(-5, -5, 2), chest=(3, 0, -3))
        shaken = raised.vary(left_wrist=(0.215, -0.345, 1.415))
        choosing = raised.vary(right_wrist=(0.010, -0.395, 1.215), right_elbow=(-0.85, 0.30, -0.50), right_hand=(34, 4, 0), right_curl=(22, 28, 10), head=(7, 0, 8))
        super().__init__("show_seals", calm, [(12, grabbed), (19, unhooked), (32, raised), (37, shaken), (42, raised), (47, shaken), (52, raised), (64, choosing), (78, choosing), (90, unhooked), (97, grabbed), (112, calm)])


class Shrug(Gesture):
    def __init__(self, calm):
        shrugged = calm.vary(
            left_wrist=(0.330, -0.255, 1.260), left_elbow=(0.60, 0.50, -0.90), left_hand=(78, -14, 0), left_curl=(6, 10, -8),
            right_wrist=(-0.330, -0.255, 1.260), right_elbow=(-0.60, 0.50, -0.90), right_hand=(78, -14, 0), right_curl=(6, 10, -8), head=(-6, 13, 4), chest=(0, 0, 0),
        )
        higher = shrugged.vary(left_wrist=(0.345, -0.260, 1.295), right_wrist=(-0.345, -0.260, 1.295), head=(-3, 15, 2), neck=(8, 0, 0))
        super().__init__("shrug", calm, [(13, shrugged), (19, higher), (34, higher), (40, shrugged), (56, calm)])


class CheckStreet(Gesture):
    def __init__(self, calm):
        wary = calm.vary(right_wrist=(-0.130, -0.245, 1.370), right_elbow=(-0.85, 0.20, -0.65), right_hand=(0, 18, 0), right_curl=(54, 62, 22))
        left = wary.vary(head=(-2, 0, 58), neck=(3, 0, 12), chest=(6, 0, 12), spine=(2, 0, 4))
        right = wary.vary(head=(-2, 0, -58), neck=(3, 0, -12), chest=(6, 0, -14), spine=(2, 0, -4))
        closer = wary.vary(right_wrist=(-0.170, -0.400, 1.350), right_hand=(60, -8, 0), right_curl=(10, 16, 0), head=(-8, 0, 0), chest=(9, 0, 3), spine=(5, 0, 0))
        beckoned = closer.vary(right_curl=(66, 74, 10), right_hand=(60, 12, 0), right_wrist=(-0.165, -0.350, 1.370))
        super().__init__("check_street", calm, [(14, left), (26, left), (42, right), (54, right), (68, closer), (74, beckoned), (80, closer), (86, beckoned), (104, calm)])


def deal_motions():
    calm = TraderAttitude()
    return [Standing(calm), QuickWalk(calm), QuickRun(), CountFavours(calm), ShowPass(calm), ShowSeals(calm), Shrug(calm), CheckStreet(calm)]
