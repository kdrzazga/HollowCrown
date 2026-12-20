import math

import numpy as np
from mathutils import Matrix, Vector

from common.modelling.sculpting import monotone_curve, smoothstep
from common.modelling.skeleton import Pose


def ease(value):
    return float(smoothstep(0.0, 1.0, value))


def key(frames, values, at):
    return float(monotone_curve(frames, values, np.array(float(at))))


def grip_frame(position, blade, knuckles):
    blade = Vector(blade).normalized()
    knuckles = Vector(knuckles)
    knuckles = (knuckles - blade * knuckles.dot(blade)).normalized()
    frame = Matrix((blade.cross(knuckles), blade, knuckles)).transposed().to_4x4()
    frame.translation = Vector(position)
    return frame


def blend_frames(first, second, amount):
    start, finish = first.to_quaternion(), second.to_quaternion()
    if start.dot(finish) < 0:
        finish.negate()
    frame = start.slerp(finish, amount).to_matrix().to_4x4()
    frame.translation = first.translation.lerp(second.translation, amount)
    return frame


class Motion:
    def __init__(self, name, frames, loops):
        self.name = name
        self.frames = frames
        self.loops = loops
        self.speed = 0.0
        self.events = {}
        self.fps = 30
        self.tumbles = False

    def apply(self, pose, frame):
        raise NotImplementedError

    def sample(self, skeleton):
        poses = []
        for frame in range(self.frames + 1):
            pose = Pose(skeleton)
            self.apply(pose, frame)
            pose.solve()
            poses.append(pose)
        return poses

    def wind(self, frame):
        return np.array([0.0, self.speed, 0.0])

    def describe(self):
        return {"frames": self.frames, "loops": self.loops, "speed": round(self.speed, 4), "events": self.events}


class TravellingMotion(Motion):
    def __init__(self, name, frames, loops, travel, travel_frames):
        super().__init__(name, frames, loops)
        self.travel = travel
        self.travel_frames = travel_frames

    def describe(self):
        details = super().describe()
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


class Idle(Motion):
    def __init__(self):
        super().__init__("idle", 120, True)

    def apply(self, pose, frame):
        phase = frame / self.frames * 2 * math.pi
        pose.rotate("spine", pitch=math.sin(phase))
        pose.rotate("chest", pitch=-1.4 * math.sin(phase - 0.6))
        pose.rotate("neck", pitch=0.7 * math.sin(phase - 0.9))
        pose.rotate("head", pitch=0.6 * math.sin(phase - 1.4), yaw=1.8 * math.sin(phase - 1.4))
        for side, sign in (("L", 1), ("R", -1)):
            pose.rotate(f"upper_arm.{side}", pitch=0.5 * math.sin(phase - 0.5), roll=-sign * 0.6 * math.sin(phase - 0.5))
            pose.rotate(f"forearm.{side}", pitch=-1.0 + 1.0 * math.sin(phase - 1.0))
            pose.curl(side, 10, 14, 4)
        if "sheath" in pose.parents:
            pose.rotate("sheath", pitch=0.4 * math.sin(phase - 1.2))
        pose.solve()


class Gait(Motion):
    def __init__(self, name, frames):
        super().__init__(name, frames, True)
        self.stance = 0.62
        self.step_front = 0.33
        self.step_back = 0.42
        self.lift = 0.07
        self.lift_peak = 0.45
        self.strike_pitch = -20.0
        self.push_pitch = 42.0
        self.pelvis_drop = 0.034
        self.bob = 0.014
        self.bob_phase = 0.0
        self.sway = 0.018
        self.hips_back = 0.0
        self.lean = 3.0
        self.hip_yaw = 6.0
        self.hip_roll = 3.0
        self.chest_yaw = 5.0
        self.arm_swing = 22.0
        self.arm_base = 2.0
        self.arm_spread = 6.0
        self.elbow = 14.0
        self.elbow_swing = 10.0
        self.finger_curl = 16.0
        self.sheath_pitch = (2.0, 2.5)
        self.sheath_yaw = 3.0
        self.sheath_inward = 8.0
        self.heel = (0.085, 0.0)
        self.ball = (-0.120, 0.0)

    def refresh_speed(self):
        duration = self.frames / self.fps
        self.speed = (self.step_front + self.step_back) / (self.stance * duration)

    def planted_ankle(self, progress, rest):
        pitch = self.strike_pitch * (1 - ease(progress / 0.22)) + self.push_pitch * ease((progress - 0.52) / 0.48)
        travel = -self.step_front + (self.step_front + self.step_back) * progress
        pivot = self.heel if pitch < 0 else self.ball
        angle = math.radians(pitch)
        offset_y, offset_z = rest.y - pivot[0], rest.z - pivot[1]
        y = pivot[0] + offset_y * math.cos(angle) - offset_z * math.sin(angle) + travel
        z = pivot[1] + offset_y * math.sin(angle) + offset_z * math.cos(angle)
        return y, z, pitch

    def foot(self, phase, rest):
        phase %= 1.0
        if phase <= self.stance:
            return self.planted_ankle(phase / self.stance, rest)
        swing = (phase - self.stance) / (1 - self.stance)
        y0, z0, pitch0 = self.planted_ankle(1.0, rest)
        y1, z1, pitch1 = self.planted_ankle(0.0, rest)
        ground = (self.step_front + self.step_back) / self.stance * (1 - self.stance)
        t2, t3 = swing * swing, swing**3
        y = (2 * t3 - 3 * t2 + 1) * y0 + (t3 - 2 * t2 + swing) * ground + (3 * t2 - 2 * t3) * y1 + (t3 - t2) * ground
        warped = swing ** (math.log(0.5) / math.log(self.lift_peak))
        z = z0 + (z1 - z0) * ease(swing) + self.lift * math.sin(math.pi * warped) ** 1.5
        pitch = pitch0 + (pitch1 - pitch0) * ease(swing)
        return y, z, pitch

    def apply(self, pose, frame):
        phase = frame / self.frames
        turn = 2 * math.pi * phase
        stride = math.cos(turn - 0.15)
        height = -self.pelvis_drop - self.bob * math.cos(2 * turn - 4 * math.pi * self.bob_phase)
        pose.rotate("hips", pitch=self.lean * 0.4, roll=self.hip_roll * math.sin(turn), yaw=self.hip_yaw * stride, shift=(-self.sway * math.sin(turn), self.hips_back, height))
        pose.rotate("spine", pitch=self.lean * 0.4, roll=-self.hip_roll * 0.6 * math.sin(turn), yaw=-self.hip_yaw * 0.6 * stride)
        pose.rotate("chest", pitch=self.lean * 0.2, roll=-self.hip_roll * 0.4 * math.sin(turn), yaw=-(self.hip_yaw * 0.4 + self.chest_yaw) * stride)
        pose.rotate("neck", pitch=-self.lean * 0.4, yaw=self.chest_yaw * 0.5 * stride)
        pose.rotate("head", pitch=-self.lean * 0.5, yaw=self.chest_yaw * 0.5 * stride)
        for side, sign in (("L", 1), ("R", -1)):
            swing = -sign * stride
            pose.rotate(f"upper_arm.{side}", pitch=self.arm_base + self.arm_swing * swing, roll=-sign * self.arm_spread)
            pose.rotate(f"forearm.{side}", pitch=-self.elbow + self.elbow_swing * swing)
            pose.curl(side, self.finger_curl, self.finger_curl * 1.2, self.finger_curl * 0.3)
        if "sheath" in pose.parents:
            rise, shake = self.sheath_pitch
            pose.rotate("sheath", pitch=rise + shake * math.sin(2 * turn - 0.9), yaw=self.sheath_yaw * math.cos(turn - 0.8) - self.sheath_inward)
        pose.solve()
        pole = pose.delta["hips"].to_3x3() @ Vector((0, -1, 0))
        for side, offset in (("R", 0.0), ("L", 0.5)):
            rest = pose.heads[f"foot.{side}"]
            y, z, pitch = self.foot(phase + offset, rest)
            pose.place_foot(side, Vector((rest.x * 0.80, y, z)), pitch, pole)
        pose.solve()


class Walk(Gait):
    def __init__(self):
        super().__init__("walk", 30)
        self.refresh_speed()


class Run(Gait):
    def __init__(self):
        super().__init__("run", 20)
        self.stance = 0.36
        self.step_front = 0.30
        self.step_back = 0.47
        self.lift = 0.23
        self.lift_peak = 0.42
        self.strike_pitch = -8.0
        self.push_pitch = 52.0
        self.pelvis_drop = 0.065
        self.bob = 0.032
        self.bob_phase = 0.18
        self.sway = 0.008
        self.lean = 13.0
        self.hip_yaw = 8.0
        self.hip_roll = 3.0
        self.chest_yaw = 9.0
        self.arm_swing = 38.0
        self.arm_base = 8.0
        self.arm_spread = 12.0
        self.elbow = 78.0
        self.elbow_swing = 14.0
        self.finger_curl = 48.0
        self.sheath_pitch = (15.0, 4.5)
        self.sheath_yaw = 4.0
        self.refresh_speed()
