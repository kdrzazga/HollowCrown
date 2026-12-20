import math

from mathutils import Vector

from common.modelling.motions import Gait, Motion


class Crouched:
    def settle(self, motion):
        motion.tumbles = True
        motion.pelvis_drop = 0.44
        motion.lean = 62.0
        motion.arm_base = -34.0
        motion.arm_spread = 10.0
        motion.elbow = 58.0
        motion.finger_curl = 24.0
        motion.sheath_pitch = (16.0, 1.5)
        motion.hips_back = 0.16


class CrouchWalk(Gait):
    def __init__(self):
        super().__init__("crouch_walk", 36)
        Crouched().settle(self)
        self.stance = 0.66
        self.step_front = 0.30
        self.step_back = 0.32
        self.lift = 0.09
        self.strike_pitch = -10.0
        self.push_pitch = 40.0
        self.bob = 0.010
        self.sway = 0.022
        self.hip_yaw = 7.0
        self.chest_yaw = 4.0
        self.arm_swing = 8.0
        self.elbow_swing = 5.0
        self.refresh_speed()


class CrouchIdle(Motion):
    def __init__(self):
        super().__init__("crouch_idle", 120, True)
        Crouched().settle(self)
        self.feet = {"L": (0.130, -0.170, 0.0, 8.0), "R": (-0.130, 0.200, 34.0, -14.0)}

    def apply(self, pose, frame):
        breath = math.sin(frame / self.frames * 2 * math.pi)
        pose.rotate("hips", pitch=self.lean * 0.4, shift=(0, self.hips_back, -self.pelvis_drop))
        pose.rotate("spine", pitch=self.lean * 0.4 + 0.8 * breath)
        pose.rotate("chest", pitch=self.lean * 0.2 - 1.0 * breath)
        pose.rotate("neck", pitch=-self.lean * 0.4 + 0.4 * breath)
        pose.rotate("head", pitch=-self.lean * 0.5 + 0.4 * breath)
        for side, sign in (("L", 1), ("R", -1)):
            pose.rotate(f"upper_arm.{side}", pitch=self.arm_base + 0.8 * breath, roll=-sign * self.arm_spread)
            pose.rotate(f"forearm.{side}", pitch=-self.elbow)
            pose.curl(side, self.finger_curl, self.finger_curl * 1.2, self.finger_curl * 0.3)
        if "sheath" in pose.parents:
            pose.rotate("sheath", pitch=self.sheath_pitch[0], yaw=-8.0)
        pose.solve()
        for side, (across, along, pitch, yaw) in self.feet.items():
            rest = pose.heads[f"foot.{side}"]
            height = rest.z + 0.11 * math.sin(math.radians(pitch))
            pose.place_foot(side, Vector((across, rest.y + along, height)), pitch, Vector((0.25 * across / abs(across), -1, 0)), yaw)
        pose.solve()
