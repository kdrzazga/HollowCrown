import math

from mathutils import Vector

from common.modelling.motions import Motion


class Jump(Motion):
    def __init__(self):
        super().__init__("jump", 30, True)
        self.tumbles = True
        self.lean = 14.0
        self.arms = {"L": (-38.0, 26.0, 52.0), "R": (22.0, 24.0, 46.0)}
        self.finger_curl = 24.0
        self.sheath_pitch = 12.0
        self.feet = {"L": (0.110, -0.200, 0.300, 4.0), "R": (-0.110, 0.260, 0.240, 42.0)}

    def apply(self, pose, frame):
        sway = math.sin(frame / self.frames * 2 * math.pi)
        pose.rotate("hips", pitch=self.lean * 0.3)
        pose.rotate("spine", pitch=self.lean * 0.4)
        pose.rotate("chest", pitch=self.lean * 0.3)
        pose.rotate("neck", pitch=-self.lean * 0.4)
        pose.rotate("head", pitch=-self.lean * 0.4)
        for side, sign in (("L", 1), ("R", -1)):
            pitch, spread, elbow = self.arms[side]
            pose.rotate(f"upper_arm.{side}", pitch=pitch + 1.5 * sway, roll=-sign * spread)
            pose.rotate(f"forearm.{side}", pitch=-elbow)
            pose.curl(side, self.finger_curl, self.finger_curl * 1.2, self.finger_curl * 0.3)
        if "sheath" in pose.parents:
            pose.rotate("sheath", pitch=self.sheath_pitch)
        pose.solve()
        for side, (across, along, lift, pitch) in self.feet.items():
            rest = pose.heads[f"foot.{side}"]
            pose.place_foot(side, Vector((across, rest.y + along, rest.z + lift + 0.008 * sway)), pitch, Vector((0.15 * across / abs(across), -1, 0)))
        pose.solve()
