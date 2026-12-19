import math

from mathutils import Matrix, Vector

from common.modelling.motions import grip_frame
from common.modelling.swordplay import Block, Cut, Dodge, DrawSword, Feint, FightMove, Lunge, Riposte, Stance, Thrust, dodges


class WardenStance(Stance):
    def __init__(self, **changes):
        grip = {"sword": (-0.202, -0.418, 1.157), "blade": (0.152, -0.780, 0.607), "edge": (-0.006, -0.614, -0.789), "elbow": (-0.191, 0.382, -0.904), "slant": (30,)}
        super().__init__(**{**grip, **changes})
        self.support_distance = 0.600
        self.support_turn = 67
        self.support_slant = -46
        self.support_pole = (0.735, -0.019, -0.038)

    def pose_support(self, pose, grip):
        amount = self["support"][0]
        pose.curl("L", 26 - 8 * amount, 32 - 14 * amount, 10)
        if amount < 0.01:
            return
        pose.solve()
        blade = (grip.to_3x3() @ Vector((0, 1, 0))).normalized()
        knuckles = Matrix.Rotation(math.radians(self.support_turn), 3, blade) @ Vector((0, -0.30, 0.95))
        palm = grip_frame(grip.translation + blade * self.support_distance, -blade, knuckles)
        pose.approach_grip("L", palm, self.support_pole, self.support_slant, amount)


class WardenMove(FightMove):
    def __init__(self, name, keys, windows, travel=(0.0, 0.0), travel_frames=(0, 1)):
        grips = self.create_grips().get(name, {})
        super().__init__(name, [(frame, stance.vary(**grips.get(frame, {}))) for frame, stance in keys], windows, travel, travel_frames)

    def create_guard(self):
        return WardenStance()

    def create_grips(self):
        return {
            "thrust": {
                5: dict(sword=(-0.255, -0.309, 1.164), blade=(0.299, -0.878, 0.373), edge=(-0.094, -0.416, -0.905), elbow=(-0.516, 0.322, -0.793), slant=46),
                10: dict(sword=(-0.149, -0.929, 1.225), blade=(0.340, -0.884, 0.322), edge=(-0.328, -0.432, -0.840), elbow=(-0.472, 0.201, -0.858), slant=46),
                12: dict(sword=(-0.149, -0.929, 1.225), blade=(0.340, -0.884, 0.322), edge=(-0.328, -0.432, -0.840), elbow=(-0.472, 0.201, -0.858), slant=46),
            },
            "cut": {
                8: dict(sword=(-0.379, -0.156, 1.611), blade=(-0.530, 0.401, 0.747), edge=(0.015, -0.877, 0.481), elbow=(-0.523, -0.581, -0.624), slant=14),
                10: dict(sword=(-0.359, -0.396, 1.529), blade=(-0.553, -0.323, 0.768), edge=(0.444, -0.894, -0.057), elbow=(-0.220, -0.269, -0.938), slant=46),
                12: dict(sword=(-0.220, -0.681, 1.210), blade=(-0.024, -0.970, 0.241), edge=(0.623, -0.203, -0.756), elbow=(-0.502, 0.202, -0.841), slant=46),
                14: dict(sword=(0.122, -0.524, 0.901), blade=(0.636, -0.647, -0.420), edge=(0.367, 0.732, -0.573), elbow=(-0.576, 0.147, -0.804), slant=46),
                17: dict(sword=(0.120, -0.439, 0.876), blade=(0.708, -0.508, -0.491), edge=(0.223, 0.820, -0.527), elbow=(-0.562, 0.181, -0.807), slant=46),
            },
            "lunge": {
                6: dict(sword=(-0.258, -0.309, 1.200), blade=(0.371, -0.831, 0.414), edge=(-0.306, -0.530, -0.791), elbow=(-0.457, 0.327, -0.827), slant=46),
                10: dict(sword=(-0.175, -0.947, 1.200), blade=(0.348, -0.877, 0.331), edge=(-0.489, -0.471, -0.734), elbow=(-0.475, 0.318, -0.821), slant=46),
                14: dict(sword=(-0.110, -1.300, 1.053), blade=(0.313, -0.889, 0.334), edge=(-0.237, -0.413, -0.879), elbow=(-0.413, 0.212, -0.886), slant=46),
                18: dict(sword=(-0.110, -1.300, 1.053), blade=(0.313, -0.889, 0.334), edge=(-0.237, -0.413, -0.879), elbow=(-0.413, 0.212, -0.886), slant=46),
            },
            "feint": {
                7: dict(sword=(-0.200, -0.740, 1.330), blade=(0.358, -0.844, 0.400), edge=(-0.740, -0.517, -0.430), elbow=(-0.385, 0.311, -0.869), slant=46),
                12: dict(sword=(-0.245, -0.455, 1.117), blade=(0.523, -0.844, 0.115), edge=(-0.421, -0.374, -0.826), elbow=(-0.668, 0.270, -0.693), slant=46),
                18: dict(sword=(-0.100, -1.020, 1.100), blade=(0.278, -0.954, 0.111), edge=(-0.149, -0.156, -0.976), elbow=(-0.391, 0.218, -0.894), slant=46),
                20: dict(sword=(-0.100, -1.020, 1.100), blade=(0.278, -0.954, 0.111), edge=(-0.149, -0.156, -0.976), elbow=(-0.391, 0.218, -0.894), slant=46),
                25: dict(sword=(-0.142, -0.693, 1.148), blade=(0.201, -0.856, 0.477), edge=(0.014, -0.484, -0.875), elbow=(-0.305, 0.304, -0.902), slant=46),
            },
            "block": {
                6: dict(sword=(-0.200, -0.400, 1.465), blade=(0.950, -0.291, 0.111), edge=(-0.310, -0.909, 0.278), elbow=(-0.744, 0.319, -0.401), slant=46),
                8: dict(sword=(-0.200, -0.400, 1.465), blade=(0.950, -0.291, 0.111), edge=(-0.310, -0.909, 0.278), elbow=(-0.744, 0.319, -0.401), slant=46),
                10: dict(sword=(-0.195, -0.340, 1.415), blade=(0.950, -0.291, 0.111), edge=(-0.310, -0.909, 0.278), elbow=(-0.744, 0.319, -0.401), slant=46),
                14: dict(sword=(-0.200, -0.400, 1.465), blade=(0.950, -0.291, 0.111), edge=(-0.310, -0.909, 0.278), elbow=(-0.744, 0.319, -0.401), slant=46),
                17: dict(sword=(-0.200, -0.400, 1.465), blade=(0.950, -0.291, 0.111), edge=(-0.310, -0.909, 0.278), elbow=(-0.744, 0.319, -0.401), slant=46),
            },
            "riposte": {
                5: dict(sword=(0.030, -0.431, 1.230), blade=(0.268, -0.511, 0.817), edge=(0.591, -0.582, -0.559), elbow=(-0.322, 0.368, -0.872), slant=30),
                7: dict(sword=(0.030, -0.431, 1.230), blade=(0.268, -0.511, 0.817), edge=(0.591, -0.582, -0.559), elbow=(-0.322, 0.368, -0.872), slant=30),
                10: dict(sword=(-0.039, -0.471, 1.219), blade=(0.351, -0.710, 0.611), edge=(0.177, -0.590, -0.788), elbow=(-0.275, 0.443, -0.853), slant=46),
                15: dict(sword=(-0.129, -1.051, 1.200), blade=(0.331, -0.890, 0.313), edge=(-0.279, -0.409, -0.869), elbow=(-0.380, 0.215, -0.899), slant=46),
                17: dict(sword=(-0.129, -1.051, 1.200), blade=(0.331, -0.890, 0.313), edge=(-0.279, -0.409, -0.869), elbow=(-0.380, 0.215, -0.899), slant=46),
            },
        }


class WardenThrust(Thrust, WardenMove):
    pass


class WardenCut(Cut, WardenMove):
    pass


class WardenLunge(Lunge, WardenMove):
    pass


class WardenFeint(Feint, WardenMove):
    pass


class WardenBlock(Block, WardenMove):
    pass


class WardenRiposte(Riposte, WardenMove):
    pass


class WardenDodge(Dodge, WardenMove):
    pass


class CallOut(WardenMove):
    def __init__(self):
        guard = self.create_guard()
        signal = guard.vary(left_arm=(-150, 26, 34), gaze=(-2, 46), torso=(2, 0, 16), hips=(0, 0.010, -0.050))
        beckon = signal.vary(left_arm=(-158, 22, 8))
        point = guard.vary(left_arm=(-98, -4, 4), gaze=(0, -4), torso=(5, 0, -12), hips=(0, -0.030, -0.060))
        super().__init__("call_out", [(10, signal), (15, beckon), (20, signal), (29, point), (44, point), (58, guard)], {"call": [10, 44]})

    def apply(self, pose, frame):
        super().apply(pose, frame)
        pose.curl("L", 8, 10, 4)
        pose.solve()


class WardenDraw(DrawSword):
    def __init__(self, blade_length, girth):
        super().__init__(blade_length, girth)
        self.guard = WardenStance()
        self.torso_bend = [0, 12, -2, 0, 0]
        self.torso_twist = [0, 30, -6, -4, 0]
        self.sheath_yaw = [0, -5, -44, -6, 0]
        self.sheath_pitch = [0, 38, 11, 3, 0]
        self.sheath_roll = [0, 123, 122, 10, 0]
        self.sheath_shift = Vector((-0.030, -0.002, 0.050))
        self.reach_pole = Vector((-0.533, -0.165, 0.203))
        self.pull_pole = Vector((-0.796, 0.418, 0.116))
        self.swing = grip_frame((-0.320, -0.464, 1.429), (0.449, -0.148, 0.310), (-0.507, -0.870, 0.100))
        self.hilt_detour = (-0.015, -0.127, 0.007)
        self.sheath_distance = 0.071
        self.sheath_turn = 42
        self.sheath_slant = -20
        self.sheath_pole = (0.636, 0.384, 0.205)

    def reach_hilt(self, pose, scabbard, amount):
        pose.approach_grip("R", scabbard, self.reach_pole, 0.0, amount, self.hilt_detour)

    def hold_sheath(self, pose, scabbard, amount):
        axis = (scabbard.to_3x3() @ Vector((0, 1, 0))).normalized()
        knuckles = Matrix.Rotation(math.radians(self.sheath_turn), 3, axis) @ (-axis).cross(Vector((-1, 0, 0)))
        on_sheath = grip_frame(scabbard.translation + axis * self.sheath_distance, -axis, knuckles)
        pose.approach_grip("L", on_sheath, self.sheath_pole, self.sheath_slant, amount)


def warden_moves():
    return [WardenThrust(), WardenCut(), WardenLunge(), WardenFeint(), WardenBlock(), WardenRiposte(), *dodges(WardenDodge)]
