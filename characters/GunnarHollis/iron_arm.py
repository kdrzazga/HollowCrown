import numpy as np
from mathutils import Vector

from common.modelling.heavyplay import VentHatch
from common.modelling.pistons import Piston

IRON_SHOULDER = np.array([-0.262, 0.010, 1.490])
IRON_ELBOW = np.array([-0.392, 0.035, 1.135])
IRON_WRIST = np.array([-0.452, -0.050, 0.790])
IRON_KNUCKLE = np.array([-0.464, -0.066, 0.660])


def unit(vector):
    return np.asarray(vector, float) / np.linalg.norm(vector)


class IronArm:
    def __init__(self, builder, skeleton):
        self.builder = builder
        self.m = builder.materials
        self.along = unit(IRON_WRIST - IRON_ELBOW)
        self.outward = unit(np.array([-1.0, 0, 0]) - self.along * (np.array([-1.0, 0, 0]) @ self.along))
        self.across = np.cross(self.along, self.outward)
        self.hinge = unit([-1.0, -0.12, -0.36])
        self.hatch = IRON_ELBOW + self.along * 0.178 + self.outward * 0.106
        hinges = [self.hatch - self.along * (0.066 - 0.036 * index) + self.outward * 0.010 for index in range(4)]
        self.vents = VentHatch(skeleton, hinges, self.across)
        self.pistons = self.create_pistons(skeleton)
        self.followers = [*self.pistons, self.vents]

    def create_pistons(self, skeleton):
        upper, lower = unit(IRON_ELBOW - IRON_SHOULDER), self.along
        back, front = np.array([0.0, 1, 0]), np.array([0.0, -1, 0])
        return [
            Piston(skeleton, "back", "upper_arm.R", "forearm.R", IRON_SHOULDER + upper * 0.105 + back * 0.082, IRON_ELBOW + lower * 0.055 + back * 0.118),
            Piston(skeleton, "outer", "upper_arm.R", "forearm.R", IRON_SHOULDER + upper * 0.110 + self.outward * 0.080 + front * 0.020, IRON_ELBOW + lower * 0.050 + self.outward * 0.108 + front * 0.030),
        ]

    def faceted(self, depth):
        def shape(t, angle):
            face = (angle + np.pi / 8) % (np.pi / 4) - np.pi / 8
            return depth * (np.cos(np.pi / 8) / np.cos(face) - 1)

        return shape

    def build(self):
        self.build_shoulder()
        self.build_upper_arm()
        self.build_elbow()
        self.build_forearm()
        self.build_vents()
        self.build_fist()
        for piston, bore in zip(self.pistons, (0.0240, 0.0200)):
            piston.build(self.builder, bore, 0.150, 0.170, self.m["iron"], self.m["steel"])

    def build_shoulder(self):
        bones = ["clavicle.R", "upper_arm.R"]
        for layer in range(3):
            spread, tilt = np.meshgrid(np.linspace(-1, 1, 27), np.linspace(0, 1, 11))
            centre = np.array([-(0.246 + layer * 0.026), 0.012, 1.462 - layer * 0.048])
            radius = 0.142 - layer * 0.004
            start, end = 2.05 - layer * 0.42, 0.50 - layer * 0.28
            lift, phi = start + (end - start) * tilt, spread * (1.34 + 0.08 * layer)
            x = centre[0] - radius * np.cos(lift) * np.cos(phi)
            y = centre[1] + radius * 1.08 * np.sin(phi) * (0.78 + 0.22 * np.cos(lift))
            z = centre[2] + radius * np.sin(lift) * (0.74 + 0.26 * np.cos(phi)) - 0.010 * np.abs(spread) ** 3
            points = np.stack([x, y, z], -1)
            obj = self.builder.add_grid(f"IronShoulder.{layer}", points, self.m["iron"], bones)
            if sum(p.normal.dot(p.center - Vector(centre)) * p.area for p in obj.data.polygons) < 0:
                obj.data.flip_normals()
            self.builder.apply_modifier(obj, "SOLIDIFY", thickness=0.009, offset=1)
            edge = points[-1][::2]
            self.builder.add_tube(f"IronShoulderEdge.{layer}", edge, [0.0070] * len(edge), self.m["iron_edge"], bones, 10, rows=40, reference=(0, 0, 1))
            for index in (2, 8, 13, 18, 24):
                away = unit(points[8, index] - centre)
                self.builder.add_stud(f"IronShoulderBolt.{layer}.{index}", points[8, index] + away * 0.010, away, 0.0095, self.m["iron_edge"], bones)

    def build_upper_arm(self):
        bones = ["upper_arm.R"]
        down = unit(IRON_ELBOW - IRON_SHOULDER)

        def at(distance):
            return IRON_SHOULDER + down * distance

        def ribs(t, angle):
            return 0.0016 * np.sin(t * 2 * np.pi * 30)

        self.builder.add_tube("IronUpperCore", [at(-0.020), at(0.050), at(0.250), at(0.350)], [(0.078, 0.078), (0.072, 0.074), (0.058, 0.060), (0.056, 0.058)], self.m["soot"], bones, 24, rows=14)
        for index, (start, finish, size) in enumerate(((0.045, 0.125, 0.085), (0.135, 0.205, 0.077), (0.215, 0.290, 0.071))):
            self.builder.add_tube(f"IronUpperBand.{index}", [at(start), at(start + 0.008), at(finish - 0.008), at(finish)], [size - 0.006, size, size - 0.003, size - 0.009], self.m["iron"], bones, 32, self.faceted(size), rows=12)
        for index, (ahead, aside) in enumerate(((-0.060, 0.030), (-0.066, -0.006))):
            hose = [at(0.030) + (aside, ahead - 0.006, 0), at(0.140) + (aside * 1.3, ahead - 0.036, 0), at(0.270) + (aside, ahead - 0.026, 0), at(0.340) + (aside * 0.6, ahead + 0.010, 0)]
            self.builder.add_tube(f"IronHose.{index}", hose, [0.0125] * 4, self.m["strap"], ["upper_arm.R", "forearm.R"], 14, ribs, rows=130, reference=(1, 0, 0))

    def build_elbow(self):
        for name, reach, size, material in (("IronElbowDrum", 0.088, 0.074, "iron"), ("IronElbowCap", 0.097, 0.056, "iron_edge")):
            ends = [IRON_ELBOW - self.hinge * reach, IRON_ELBOW - self.hinge * (reach - 0.010), IRON_ELBOW + self.hinge * (reach - 0.010), IRON_ELBOW + self.hinge * reach]
            self.builder.add_tube(name, ends, [size - 0.008, size, size, size - 0.008], self.m[material], ["forearm.R"], 32, self.faceted(size), rows=10, reference=(0, 1, 0))
        first = unit(np.cross(self.hinge, (0, 0, 1)))
        second = np.cross(self.hinge, first)
        for sign in (1, -1):
            face = IRON_ELBOW + self.hinge * sign * 0.0975
            self.builder.add_stud(f"IronElbowCore.{sign}", face, self.hinge * sign, 0.0200, self.m["leyiron"], ["forearm.R"])
            for index, angle in enumerate(np.linspace(0, 2 * np.pi, 6, endpoint=False)):
                spot = face + (first * np.cos(angle) + second * np.sin(angle)) * 0.0390 - self.hinge * sign * 0.0010
                self.builder.add_stud(f"IronElbowBolt.{sign}.{index}", spot, self.hinge * sign, 0.0070, self.m["iron"], ["forearm.R"])

    def build_forearm(self):
        bones = ["forearm.R"]
        reference = tuple(self.outward)

        def at(distance):
            return IRON_ELBOW + self.along * distance

        sizes = [(0.066, 0.066), (0.094, 0.098), (0.106, 0.110), (0.104, 0.106), (0.088, 0.090), (0.072, 0.076)]
        self.builder.add_tube("IronForearm", [at(0.030), at(0.052), at(0.120), at(0.230), at(0.310), at(0.345)], sizes, self.m["iron"], bones, 48, self.faceted(0.100), rows=34, reference=reference)
        for index, (distance, size) in enumerate(((0.066, 0.103), (0.292, 0.098), (0.340, 0.078))):
            self.builder.add_tube(f"IronForearmBand.{index}", [at(distance - 0.012), at(distance - 0.008), at(distance + 0.008), at(distance + 0.012)], [size, size + 0.006, size + 0.006, size], self.m["iron_edge"], bones, 48, self.faceted(size), rows=8, reference=reference)
            for turn in np.linspace(0, 2 * np.pi, 8, endpoint=False):
                away = self.outward * np.cos(turn) + self.across * np.sin(turn)
                self.builder.add_stud(f"IronForearmBolt.{index}.{turn:.2f}", at(distance) + away * (size + 0.005), away, 0.0070, self.m["iron"], bones)
        self.builder.add_tube("IronWrist", [at(0.335), at(0.372)], [(0.058, 0.062), (0.052, 0.058)], self.m["soot"], ["forearm.R", "hand.R"], 24, rows=8, reference=reference)
        for sign in (1, -1):
            rail = [at(0.080) + self.across * sign * 0.100, at(0.180) + self.across * sign * 0.112, at(0.280) + self.across * sign * 0.100]
            self.builder.add_tube(f"IronForearmRail.{sign}", rail, [0.0110, 0.0130, 0.0110], self.m["iron_edge"], bones, 12, rows=20, reference=reference)

    def build_vents(self):
        bones, reference = ["forearm.R"], tuple(self.outward)
        frame = [(-0.052, -0.088), (0.052, -0.088), (0.052, 0.088), (-0.052, 0.088)]
        opening = [(-0.041, -0.075), (0.041, -0.075), (0.041, 0.075), (-0.041, 0.075)]
        self.builder.add_plate("VentFrame", frame, 0.034, self.hatch - self.outward * 0.004, self.outward, -self.along, self.m["iron_edge"], bones, hole=opening, bevel=0.003)
        self.builder.add_plate("VentHollow", opening, 0.004, self.hatch - self.outward * 0.006, self.outward, -self.along, self.m["soot"], bones)
        for index in range(6):
            place = self.hatch - self.along * (0.058 - 0.0232 * index) - self.outward * 0.0005
            self.builder.add_tube(f"VentCoil.{index}", [place - self.across * 0.040, place, place + self.across * 0.040], [0.0068] * 3, self.m["ember"], bones, 12, rows=8, reference=reference)
        for index, name in enumerate(self.vents.names):
            centre = self.hatch - self.along * (0.048 - 0.036 * index) + self.outward * 0.0105
            blade = [(-0.0400, -0.0177), (0.0400, -0.0177), (0.0400, 0.0177), (-0.0400, 0.0177)]
            self.builder.add_plate(f"VentLouver.{index}", blade, 0.0050, centre, self.outward, -self.along, self.m["iron"], [name])
            for sign in (1, -1):
                self.builder.add_stud(f"VentRivet.{index}.{sign}", centre + self.across * sign * 0.032 + self.outward * 0.0020, self.outward, 0.0042, self.m["iron_edge"], [name])

    def build_fist(self):
        palm = [IRON_WRIST - self.along * 0.010, IRON_WRIST + (-0.004, -0.004, -0.030), IRON_WRIST + (-0.010, -0.012, -0.085), IRON_KNUCKLE + (0, 0, 0.004), IRON_KNUCKLE + (0, -0.001, -0.010)]
        self.builder.add_tube("IronPalm", palm, [(0.046, 0.052), (0.046, 0.066), (0.044, 0.084), (0.042, 0.088), (0.030, 0.076)], self.m["iron"], ["hand.R"], 32, self.faceted(0.060), rows=22)
        back = IRON_WRIST + np.array([-0.054, -0.008, -0.072])
        self.builder.add_plate("IronBackPlate", [(-0.066, -0.052), (0.066, -0.052), (0.076, -0.010), (0.060, 0.056), (-0.060, 0.056), (-0.076, -0.010)], 0.012, back, (-1, 0, 0.09), (0, 0, 1), self.m["iron_edge"], ["hand.R"], bevel=0.004)
        for index, (offset, size, length) in enumerate(((-0.066, 0.0190, 0.125), (-0.022, 0.0200, 0.135), (0.022, 0.0195, 0.128), (0.063, 0.0175, 0.108))):
            root = IRON_KNUCKLE + np.array([0.000, offset, 0.006])
            middle = root + np.array([0.003, -0.004, -0.076 * length / 0.128])
            tip = root + np.array([0.028, -0.006, -length])
            self.builder.add_tube(f"IronFinger.{index}", [root, root * 0.5 + middle * 0.5, middle], [size * 1.08, size, size * 0.94], self.m["iron"], ["fingers.R"], 16, self.faceted(size), rows=8)
            self.builder.add_tube(f"IronFingertip.{index}", [middle + (0, 0, 0.004), middle * 0.45 + tip * 0.55, tip], [size * 0.96, size * 0.90, size * 0.55], self.m["iron"], ["fingertips.R"], 16, self.faceted(size), rows=8)
            self.builder.add_stud(f"IronKnuckle.{index}", root + (-0.034, 0, 0.004), (-1, 0, -0.3), 0.0175, self.m["iron_edge"], ["hand.R"])
            self.builder.add_stud(f"IronFingerJoint.{index}", middle + (-size * 0.80, 0, 0), (-1, 0, 0), size * 0.62, self.m["iron_edge"], ["fingers.R"])
        thumb = [IRON_WRIST + (0.006, -0.058, -0.045), IRON_WRIST + (0.016, -0.098, -0.092), IRON_WRIST + (0.028, -0.118, -0.140)]
        self.builder.add_tube("IronThumb", thumb, [0.0235, 0.0210, 0.0140], self.m["iron"], ["thumb.R"], 16, self.faceted(0.021), rows=10)
