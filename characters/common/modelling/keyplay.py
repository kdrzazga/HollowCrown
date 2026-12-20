import math

from mathutils import Matrix, Vector

from common.modelling.motions import Idle, Motion, Run, Walk, ease, grip_frame
from common.modelling.sneakplay import CrouchIdle, CrouchWalk
from common.modelling.swordplay import Armed


class KeyHold:
    def __init__(self):
        self.position = Vector((-0.230, -0.330, 1.150))
        self.key = Vector((0.260, -0.920, 0.290)).normalized()
        self.knuckles = Vector((-0.094, -0.330, -0.905))
        self.elbow = (-0.516, 0.322, -0.793)
        self.slant = 46
        self.curls = 62, 80, 30

    def apply(self, pose, reach=0.0, twist=0.0):
        pose.curl("R", *self.curls)
        position = self.position + Vector((0.090, -0.170, -0.060)) * reach
        knuckles = Matrix.Rotation(math.radians(twist), 3, self.key) @ self.knuckles
        pose.place_grip("R", pose.delta["chest"] @ grip_frame(position, self.key, knuckles), self.elbow, self.slant)
        pose.solve()


class TurnKey(Motion):
    def __init__(self):
        super().__init__("use_keys", 44, False)
        self.base = Idle()
        self.hold = KeyHold()
        self.turned = 24
        self.events = {"key_turned": self.turned}

    def apply(self, pose, frame):
        self.base.apply(pose, 0)
        back = ease((frame - 30) / 14)
        self.hold.apply(pose, ease(frame / 11) * (1 - back), 70 * ease((frame - 12) / 12) * (1 - back))


def key_motions():
    gaits = (Idle(), "idle"), (Walk(), "walk"), (Run(), "run"), (CrouchIdle(), "crouch_idle"), (CrouchWalk(), "crouch_walk")
    return [*(Armed(motion, KeyHold(), f"{name}_keys") for motion, name in gaits), TurnKey()]
