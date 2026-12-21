import sys
import traceback
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from common.modelling.blindplay import MAP_AXIS, MAP_HOLD, STAFF_ABOVE_HAND, STAFF_BELOW_HAND, blind_motions
from common.modelling.character import HumanoidBuilder
from common.modelling.fallplay import Death, StaffForward
from common.modelling.head import CHIN_HEIGHT, EYE_X, EYE_Z, VariedHead
from common.modelling.sculpting import MaterialLibrary, bump, fractal_noise, monotone_curve, smoothstep, superellipse, value_noise
from common.modelling.skeleton import HumanoidSkeleton
from Fisherwoman.build_fisherwoman import FisherOutfit

SHOULDER_SHIFT = -0.008
MONK_SKIN = np.array([0.755, 0.600, 0.505])


class IlsenMaterials(MaterialLibrary):
    def define(self):
        return super().define() | {
            "robe": self.make_cloth("MonkWool", (0.265, 0.180, 0.120), 11),
            "under_robe": self.make_cloth("UnderRobe", (0.430, 0.350, 0.250), 15),
            "linen": self.make_cloth("BlindfoldLinen", (0.720, 0.665, 0.560), 21),
            "rope": self.make_cloth("CordRope", (0.560, 0.470, 0.330), 37),
            "parchment": self.make("Parchment", (0.6, 0.5, 0.35), 0.82, colour_map=self.make_parchment()),
            "tube": self.make("TubeLeather", (0.120, 0.066, 0.036), 0.52, normal=self.leather_normal),
            "tube_pale": self.make("TubeRawhide", (0.400, 0.290, 0.170), 0.60, normal=self.leather_normal),
            "brass": self.make("DullBrass", (0.380, 0.265, 0.110), 0.46, metallic=0.9),
            "body_skin": self.make("BodySkin", (0.5, 0.35, 0.28), 0.60, colour_map=self.make_cloth_colour("body_skin_colour", MONK_SKIN, 0.09, 3)),
            "inked_skin": self.make("InkedSkin", (0.1, 0.09, 0.09), 0.58, colour_map=self.make_ink_stains()),
            "boots": self.make("MonkShoes", (0.052, 0.034, 0.024), 0.60, normal=self.leather_normal),
            "wood": self.make("StaffAsh", (0.5, 0.4, 0.3), 0.58, colour_map=self.make_wood()),
            "inkwell": self.make("InkwellHorn", (0.030, 0.026, 0.026), 0.24),
        }

    def make_parchment(self):
        ys, xs = np.mgrid[0:512, 0:512] / 512
        colour = np.array([0.700, 0.585, 0.400]) * (1 + 0.24 * fractal_noise(xs * 7, ys * 7, 4, 3) + 0.10 * fractal_noise(xs * 60, ys * 60, 2, 8))[..., None]

        def ink(mask):
            colour[:] += (np.array([0.200, 0.125, 0.080]) - colour) * np.clip(mask, 0, 1)[..., None]

        field = fractal_noise(xs * 5 + 3, ys * 5, 4, 17)
        for level in (-0.18, -0.05, 0.08, 0.21):
            ink(0.65 * np.exp(-(((field - level) / 0.007) ** 2)))
        ink(0.50 * (np.abs((xs * 8) % 1 - 0.5) < 0.010) + 0.50 * (np.abs((ys * 8) % 1 - 0.5) < 0.010))
        return self.save_image("parchment_colour", colour)

    def make_ink_stains(self):
        ys, xs = np.mgrid[0:256, 0:256] / 256
        stain = smoothstep(-0.30, 0.12, fractal_noise(xs * 12, ys * 12, 4, 29))[..., None]
        return self.save_image("inked_skin_colour", MONK_SKIN * 0.80 * (1 - 0.92 * stain) + np.array([0.030, 0.026, 0.034]) * 0.92 * stain)

    def make_wood(self):
        ys, xs = np.mgrid[0:512, 0:512] / 512
        grain = fractal_noise(xs * 46, ys * 4, 4, 13)
        return self.save_image("staff_wood_colour", np.array([0.330, 0.225, 0.145]) * (1 + 0.55 * grain)[..., None])


class IlsenHead(VariedHead):
    def __init__(self, builder):
        super().__init__(builder, "")
        self.texture_size = 2048
        self.skin_tone = MONK_SKIN
        self.ear_tone = np.array([0.715, 0.500, 0.420])
        self.hair_dark, self.hair_range = np.array([0.560, 0.550, 0.530]), np.array([0.260, 0.255, 0.245])
        self.scalp_tone, self.brow_tone, self.beard_tone = (0.640, 0.540, 0.470), (0.700, 0.660, 0.610), (0.680, 0.600, 0.540)
        self.stubble = (0.20, 0.20)
        self.hair_volume, self.hair_shag, self.hair_floor = 1.15, 0.0085, -0.005
        self.neck_size = (0.0425, 0.035, 0.057)
        self.size = np.array([0.905, 0.980, 1.035])
        self.jowls = -0.080
        self.eye_size = 0.90
        self.nose_width, self.nose_out, self.nose_drop = 0.10, 0.0052, 0.0050
        self.mouth_width, self.mouth_drop = 0.04, 0.0010
        self.brow_drop = 0.0020
        self.beard_length, self.moustache_length = 0.0360, 0.0078
        self.beard_edge = (84, 60)
        self.budgets |= {"Head": 9000, "Hair": 3400, "Beard": 3000, "Moustache": 900, "Ear": 700, "Eye": 60}

    def hair_inside(self, azimuth, z):
        turn = np.degrees(np.abs(azimuth))
        crown = monotone_curve([0, 60, 84, 110, 140, 180], [0.0900, 0.1000, 0.1560, 0.1720, 0.1780, 0.1800], turn)
        wisps = 0.007 * value_noise(azimuth * 13, azimuth * 0 + 5, 12)
        nape = monotone_curve([0, 100, 125, 150, 180], [0.0, 0.0, -0.026, -0.052, -0.056], turn)
        return np.minimum(super().hair_inside(azimuth, z) - nape, crown + wisps - z)

    def relief(self, x, z):
        ax = np.abs(x)
        out = super().relief(x, z)
        out -= 0.0078 * bump(ax - 0.0440, z - 0.0660, 0.0130, 0.0170)
        out += 0.0036 * bump(ax - 0.0500, z - 0.0950, 0.0110, 0.0070)
        out += 0.0044 * bump(ax, z - 0.1010, 0.0056, 0.0080)
        out -= 0.0016 * bump(ax, z - 0.0480, 0.0230, 0.0080)
        return out - 0.0011 * self.age_lines(x, ax, z)

    def age_lines(self, x, ax, z):
        forehead = sum(np.exp(-0.5 * ((z - height - 0.0018 * np.sin(x * 105 + shift)) / 0.0010) ** 2) for height, shift in ((0.1500, 0.2), (0.1575, 1.6), (0.1655, 2.4), (0.1740, 0.9), (0.1815, 1.9))) * smoothstep(0.050, 0.030, ax)
        fold = np.exp(-0.5 * ((ax - 0.0190 - (0.078 - z) * 0.52) / 0.0024) ** 2) * smoothstep(0.052, 0.060, z) * smoothstep(0.088, 0.076, z)
        hollow = sum(np.exp(-0.5 * ((ax - 0.0440 - shift - 0.16 * (0.080 - z)) / 0.0012) ** 2) for shift in (0.0, 0.0050)) * smoothstep(0.060, 0.068, z) * smoothstep(0.092, 0.080, z)
        return forehead + 2.2 * fold + 0.8 * hollow

    def paint_marks(self, tint, x, azimuth, z, front, scalp):
        ax = np.abs(x)
        tint(front * 0.42 * np.clip(self.age_lines(x, ax, z), 0, 1), (0.520, 0.340, 0.260))
        spots = smoothstep(0.28, 0.40, fractal_noise(azimuth * 12, z * 100, 3, 57)) * smoothstep(0.120, 0.150, z)
        tint(0.36 * spots, (0.560, 0.370, 0.260))
        tint(front * 0.26 * bump(ax, z - 0.0800, 0.0130, 0.0100), (0.740, 0.400, 0.320))
        ragged = 0.0035 * fractal_noise(azimuth * 30, z * 200, 3, 63)
        for side in (1, -1):
            burn = np.hypot((x - side * (EYE_X + 0.004)) / 0.0235, (z - EYE_Z + 0.004) / 0.0245) + ragged * 60
            tint(front * 0.60 * smoothstep(1.15, 0.80, burn), (0.700, 0.360, 0.300))
        smudge = bump(x - 0.030, z - 0.0745, 0.0048, 0.0030) + bump(x - 0.036, z - 0.0695, 0.0040, 0.0026)
        tint(front * 0.55 * smudge, (0.110, 0.090, 0.095))

    def build(self):
        super().build()
        self.build_blindfold()

    def build_blindfold(self):
        linen = self.builder.materials["linen"]
        theta, z = np.meshgrid(self.theta, np.linspace(0.0965, 0.1405, 22))
        x, forward = self.surface(theta, z)
        facing = smoothstep(0.1, 0.5, np.cos(theta))
        forward = forward + facing * (0.0125 * bump(np.abs(x) - 0.0310, z - 0.1185, 0.0160, 0.0110) - 0.0040 * bump(x, z - 0.1010, 0.0070, 0.0090))
        folds = 0.0013 * np.sin((z - 0.0965) * 620 + 1.4 * np.sin(theta * 3) + 2.0 * np.sin(theta)) + 0.0006 * np.sin(z * 1500 + theta * 9)
        reach = np.maximum(np.hypot(x, forward), 0.02)
        ear = 0.0105 * np.exp(-0.5 * ((np.degrees(np.abs(theta)) - 97) / 13) ** 2)
        scale = 1 + (0.0062 + folds + ear) / reach
        rise = 0.005 * smoothstep(0.6, np.pi, np.abs(theta))
        points = self.to_world(x * scale, forward * scale, z + rise)
        band = self.builder.add_grid("Blindfold", points, linen, ["head"], np.stack([theta * 1.6, z * 13], -1))
        self.builder.recalculate(band)
        self.builder.apply_modifier(band, "SOLIDIFY", thickness=0.0026, offset=-1)
        knot = np.array([0.004, 0.1125, CHIN_HEIGHT + 0.1270])
        self.builder.add_tube("BlindfoldKnot", [knot + (-0.016, -0.004, 0.005), knot + (0, 0.004, 0), knot + (0.016, -0.004, -0.005)], [(0.0085, 0.0095), (0.0110, 0.0130), (0.0085, 0.0095)], linen, ["head"], 18, rows=12)
        for side, length, seed in ((1, 0.165, 0.4), (-1, 0.215, 1.9)):
            fall = np.linspace(0, 1, 16)
            middle = np.stack([knot[0] + side * (0.004 + 0.026 * fall), knot[1] + 0.004 + 0.020 * np.sin(fall * 2.6), knot[2] - length * fall], -1)
            half = 0.0075 + 0.0105 * smoothstep(0.0, 0.5, fall)
            cloth = np.stack([middle + np.stack([half * across, 0.0030 * np.sin(across * 3 + fall * 9 + seed), 0.006 * across * fall], -1) for across in np.linspace(-1, 1, 7)], 1)
            tail = self.builder.add_grid(f"BlindfoldTail.{side}", cloth, linen, self.tail_weights)
            self.builder.apply_modifier(tail, "SOLIDIFY", thickness=0.0020, offset=0)

    def tail_weights(self, points):
        head = smoothstep(1.560, 1.680, points[:, 2])
        return {"head": head, "neck": 1 - head}


class IlsenOutfit(FisherOutfit):
    def __init__(self, builder):
        super().__init__(builder, None)
        self.arm_shift = SHOULDER_SHIFT
        self.coat_keys = [0.11, 0.30, 0.50, 0.65, 0.80, 0.92, 1.03, 1.12, 1.22, 1.33, 1.42, 1.48, 1.53, 1.56]
        self.coat_width = [0.262, 0.250, 0.234, 0.215, 0.195, 0.177, 0.153, 0.158, 0.162, 0.165, 0.160, 0.147, 0.102, 0.066]
        self.coat_front = [0.212, 0.200, 0.182, 0.164, 0.147, 0.133, 0.115, 0.117, 0.119, 0.121, 0.112, 0.093, 0.067, 0.055]
        self.coat_back = [0.228, 0.212, 0.190, 0.169, 0.151, 0.137, 0.115, 0.116, 0.122, 0.130, 0.129, 0.119, 0.099, 0.077]
        self.mantle_keys = [1.300, 1.340, 1.400, 1.460, 1.500, 1.530, 1.556]
        self.mantle_width = [0.290, 0.287, 0.276, 0.252, 0.212, 0.144, 0.070]
        self.mantle_front = [0.168, 0.165, 0.157, 0.143, 0.121, 0.088, 0.058]
        self.mantle_back = [0.172, 0.168, 0.160, 0.146, 0.130, 0.108, 0.080]

    def build(self):
        self.build_robe()
        self.build_cowl()
        self.build_cord()
        for side, label in ((1, "L"), (-1, "R")):
            self.build_sleeve(side, label)
            self.build_hand(side, label)
            self.build_leg(side, label)
        self.build_back_tubes()
        self.build_straps()
        self.build_belt_gear()
        self.build_staff()

    def build_robe(self):
        for name, material, low, inset, pleat, rows in (("UnderRobe", "under_robe", 0.105, -0.018, 11, 22), ("Robe", "robe", 0.165, 0.0, 9, 50)):
            theta, rise = np.meshgrid(np.linspace(-np.pi, np.pi, 109), np.linspace(0, 1, rows))
            hem = low + 0.012 * value_noise(theta * 4, theta * 0 + 1, 7)
            top = 1.020 if name == "UnderRobe" else 1.548
            z = hem + (top - hem) * rise
            loose = smoothstep(1.02, 0.50, z)
            folds = 0.0165 * np.sin(theta * pleat + 1.2 * np.sin(theta * 2 + 0.6)) * loose + self.coat_folds(theta, z) * (1 - loose)
            obj = self.builder.add_grid(name, self.torso_point(theta, z, inset + folds), self.m[material], self.coat_weights, np.stack([theta / np.pi * 8, z * 13], -1))
            self.finish_cloth(obj, 0.0045)
        around = np.linspace(-np.pi, np.pi, 97)
        edge = self.torso_point(around, 0.172 + 0.012 * value_noise(around * 4, around * 0 + 1, 7), 0.0165 * np.sin(around * 9 + 1.2 * np.sin(around * 2 + 0.6)))
        self.builder.add_tube("RobeHem", edge, [0.0048] * 97, self.m["tube"], self.coat_weights, 8, rows=200, reference=(0.01, 0.02, 1))

    def build_cowl(self):
        theta, rise = np.meshgrid(np.linspace(-np.pi, np.pi, 97), np.linspace(0, 1, 22))
        low = 1.325 - 0.085 * np.exp(-((theta / 0.55) ** 2)) - 0.060 * np.exp(-(((np.abs(theta) - np.pi) / 0.6) ** 2))
        z = low + (1.556 - low) * rise
        folds = 0.0055 * np.sin(theta * 9 + 1.4 * np.sin(theta * 2)) * (1 - rise) ** 1.2
        obj = self.builder.add_grid("Cowl", self.mantle_point(theta, np.maximum(z, 1.300), folds) + np.stack([0 * z, 0 * z, np.minimum(z - 1.300, 0)], -1), self.m["robe"], self.arm_cover_weights, np.stack([theta / np.pi * 8, z * 13], -1))
        self.finish_cloth(obj, 0.0050)

        def creases(t, angle):
            return 0.0055 * np.sin(angle * 3 + 2.4 * np.sin(t * 4 * np.pi)) + 0.0032 * np.sin(t * 2 * np.pi * 12 + angle * 2)

        turn = np.linspace(-np.pi, np.pi, 49)
        x, forward = superellipse(turn, 0.083, 0.070, 0.094, 2.1)
        path = np.stack([x, 0.010 - forward, 1.552 - 0.020 * np.cos(turn)], -1)
        self.builder.add_tube("CowlRoll", path, [(0.0300, 0.0205)] * 49, self.m["robe"], ["chest", "neck"], 30, creases, rows=130, reference=(0, 0, 1))
        bend = np.linspace(-1.30, 1.30, 11)
        hood = np.stack([0.112 * np.sin(bend), 0.026 + 0.106 * np.cos(bend), 1.526 - 0.052 * np.cos(bend) ** 2], -1)
        thick = 0.016 + 0.034 * np.cos(bend * 1.15) ** 2
        self.builder.add_tube("HoodDown", hood, np.stack([thick * 1.15, thick * 0.82], 1), self.m["robe"], ["chest"], 30, creases, rows=64, reference=(0, 0, 1))

    def build_cord(self):
        def twist(t, angle):
            return 0.0012 * np.cos(2 * angle - t * 2 * np.pi * 60)

        around = np.linspace(-np.pi, np.pi, 73)
        for index, height in enumerate((1.026, 1.040)):
            loop = self.torso_point(around, height + 0.004 * np.sin(around * 2 + index), 0.010)
            self.builder.add_tube(f"Cord.{index}", loop, [0.0068] * 73, self.m["rope"], ["hips", "spine"], 12, twist, rows=230, reference=(0.01, 0.02, 1))
        knot = self.torso_point(np.array(0.20), np.array(1.032), 0.018)
        self.builder.add_tube("CordKnot", [knot + (-0.015, 0, 0.004), knot, knot + (0.015, 0.002, -0.004)], [0.0090, 0.0140, 0.0090], self.m["rope"], ["hips"], 14, rows=10, reference=(0, 0, 1))
        for index, (angle, length) in enumerate(((0.15, 0.420), (0.27, 0.350))):
            heights = np.linspace(1.026, 1.026 - length, 12)
            fall = self.torso_point(np.full(12, angle), heights, 0.020)
            self.builder.add_tube(f"CordEnd.{index}", fall, [0.0062] * 12, self.m["rope"], self.coat_weights, 12, lambda t, a: 0.0011 * np.cos(2 * a - t * 2 * np.pi * 16), rows=90, reference=(1, 0, 0))
            for place in (4, 8, 11):
                self.builder.add_tube(f"CordEndKnot.{index}.{place}", [fall[place] + (0, 0, 0.011), fall[place], fall[place] - (0, 0, 0.011)], [0.0060, 0.0115, 0.0060], self.m["rope"], self.coat_weights, 12, rows=8, reference=(1, 0, 0))

    def build_sleeve(self, side, label):
        bones = [f"upper_arm.{label}", f"forearm.{label}"]
        path = self.arm_path(side)
        joint = np.array([side * (0.19 + self.arm_shift), 0.010, 1.485])
        dome = [joint + np.array([side * lean, 0, rise]) for lean, rise in ((-0.008, 0.020), (-0.006, 0.016), (-0.003, 0.008), (0.0, -0.004))]
        wide = np.concatenate([dome, path[1:]])
        radii = [(0.0008, 0.0008), (0.015, 0.018), (0.027, 0.031), (0.034, 0.039), (0.040, 0.044), (0.046, 0.050), (0.053, 0.058), (0.062, 0.071), (0.072, 0.086)]

        def creases(t, angle):
            elbow = np.exp(-0.5 * ((t - 0.56) / 0.13) ** 2)
            return 0.0050 * np.sin(t * 46 + 2.4 * np.sin(angle + side)) * elbow + 0.0060 * np.sin(angle * 4 + t * 8) * smoothstep(0.45, 1.0, t)

        self.add_ragged_tube(f"Sleeve.{label}", wide, radii, self.m["robe"], bones, 0.020, 3 + side, 40, 60, creases)
        self.builder.add_tube(f"UnderSleeve.{label}", path[3:], [(0.0400, 0.0430), (0.0370, 0.0400), (0.0330, 0.0375)], self.m["under_robe"], bones, 28, lambda t, a: 0.0016 * np.sin(t * 60), rows=34)

    def build_hand(self, side, label):
        first = len(self.builder.parts)
        super().build_hand(side, label)
        for obj, _ in self.builder.parts[first:]:
            obj.data.materials.append(self.m["inked_skin"])
            for polygon in obj.data.polygons:
                x, y, z = polygon.center
                reach = 0.850 + 0.030 * float(value_noise(np.array(y * 60), np.array(z * 50), 5)) - 0.030 * (side < 0)
                polygon.material_index = int(z < reach)

    def add_map_tube(self, name, start, finish, size, material, bones, end="cap"):
        start, finish = np.asarray(start, float), np.asarray(finish, float)
        along = (finish - start) / np.linalg.norm(finish - start)
        reference = (0.31, 0.11, 0.2)
        self.builder.add_tube(f"{name}.Body", [start, finish], [size, size], self.m[material], bones, 22, rows=10, reference=reference)
        self.builder.add_tube(f"{name}.Foot", [start - along * 0.010, start - along * 0.006, start + along * 0.026], [size * 0.80, size * 1.10, size * 1.10], self.m["tube"], bones, 22, rows=6, reference=reference)
        rim = finish - along * 0.004
        self.builder.add_tube(f"{name}.Rim", [rim - along * 0.012, rim + along * 0.004], [size * 1.12] * 2, self.m["brass"], bones, 22, rows=4, reference=reference)
        if end == "map":
            self.add_rolled_map(name, finish - along * 0.030, finish + along * 0.062, size * 0.74, bones)
        if end == "cap":
            self.builder.add_tube(f"{name}.Cap", [finish - along * 0.002, finish + along * 0.024, finish + along * 0.036, finish + along * 0.040], [size * 1.06, size * 1.02, size * 0.74, size * 0.20], self.m["tube"], bones, 22, rows=12, reference=reference)
        for share in (0.30, 0.68):
            centre = start + (finish - start) * share
            self.builder.add_tube(f"{name}.Band.{share}", [centre - along * 0.008, centre + along * 0.008], [size * 1.07] * 2, self.m["strap"], bones, 22, rows=4, reference=reference)

    def add_rolled_map(self, name, start, finish, size, bones):
        start, finish = np.asarray(start, float), np.asarray(finish, float)
        along = (finish - start) / np.linalg.norm(finish - start)
        first = np.cross(along, (0.4, 0.9, 0.1))
        first /= np.linalg.norm(first)
        second = np.cross(along, first)
        turn, place = np.meshgrid(np.linspace(0, 2 * np.pi * 2.6, 72), np.linspace(0, 1, 5))
        reach = size * (1 - 0.42 * turn / turn.max())
        points = start + (finish - start) * place[..., None] + first * (reach * np.cos(turn))[..., None] + second * (reach * np.sin(turn))[..., None]
        sheet = self.builder.add_grid(f"{name}.Map", points, self.m["parchment"], bones, np.stack([turn / 8, place * np.linalg.norm(finish - start) * 4], -1))
        self.builder.apply_modifier(sheet, "SOLIDIFY", thickness=0.0011, offset=0)

    def build_back_tubes(self):
        bones = ["chest"]
        tubes = [
            ((-0.150, 0.205, 1.085), (0.205, 0.172, 1.725), 0.0400, "tube", "cap"), ((0.135, 0.212, 1.065), (-0.215, 0.180, 1.665), 0.0365, "tube_pale", "map"),
            ((-0.045, 0.262, 1.050), (0.085, 0.232, 1.760), 0.0330, "tube_pale", "cap"), ((0.045, 0.270, 1.105), (-0.095, 0.246, 1.695), 0.0290, "tube", "map"),
            ((-0.215, 0.215, 1.215), (0.265, 0.190, 1.470), 0.0310, "tube", "cap"),
        ]
        for index, (start, finish, size, material, end) in enumerate(tubes):
            self.add_map_tube(f"BackTube.{index}", start, finish, size, material, bones, end)
        self.add_rolled_map("LooseRollA", (-0.120, 0.246, 1.180), (0.160, 0.238, 1.620), 0.0175, bones)
        self.add_rolled_map("LooseRollB", (0.090, 0.292, 1.120), (0.020, 0.270, 1.640), 0.0160, bones)
        for index, height in enumerate((1.262, 1.452)):
            turn = np.linspace(0, 2 * np.pi, 25)
            wrap = np.stack([0.114 * np.cos(turn) - 0.012, 0.228 + 0.076 * np.sin(turn), height + 0.016 * np.sin(turn + index)], -1)
            self.builder.add_tube(f"BundleRope.{index}", wrap, [0.0065] * 25, self.m["rope"], bones, 12, lambda t, a: 0.0012 * np.cos(2 * a - t * 2 * np.pi * 30), rows=130, reference=(0.01, 0.02, 1))

    def cover_point(self, angle, height, lift):
        points = self.torso_point(angle, height, lift)
        mantle = self.mantle_point(angle, np.maximum(height, 1.300), lift)
        low = 1.325 - 0.085 * np.exp(-((angle / 0.55) ** 2))
        share = smoothstep(low - 0.030, low + 0.010, height)[:, None]
        outer = np.where(np.linalg.norm(mantle[:, :2], axis=1, keepdims=True) > np.linalg.norm(points[:, :2], axis=1, keepdims=True), mantle, points)
        outer[:, 2] = height
        return points * (1 - share) + outer * share

    def build_straps(self):
        at = np.linspace(0, 1, 44)
        for name, sign in (("Left", 1), ("Right", -1)):
            angle = sign * (0.62 - 1.75 * at)
            height = 1.500 - 0.360 * at**1.08
            centre = self.cover_point(angle, height, 0.013)
            along = np.gradient(centre, axis=0)
            along /= np.linalg.norm(along, axis=1)[:, None]
            outward = np.stack([np.sin(angle), -np.cos(angle), 0 * angle + 0.12], -1)
            across = np.cross(outward, along)
            across /= np.linalg.norm(across, axis=1)[:, None]
            strip = np.stack([centre + across * wide + outward * (out + 0.003 * (sign > 0)) for wide, out in ((-0.014, -0.004), (-0.014, 0.003), (0.014, 0.003), (0.014, -0.004))], 1)
            self.builder.recalculate(self.builder.add_grid(f"Strap{name}", strip, self.m["strap"], ["chest", "spine"], wrap=True, cap_start=True, cap_end=True))
            over = np.array([centre[0], centre[0] + (0, 0.040, 0.052), (centre[0][0] * 0.96, 0.060, 1.558), (centre[0][0] * 0.90, 0.150, 1.500)])
            self.builder.add_tube(f"StrapOver{name}", over, [(0.0140, 0.0038)] * 4, self.m["strap"], ["chest"], 12, rows=26, reference=(0.02, 0.4, 1))
        for index, place in enumerate((14, 19, 24)):
            angle, height = 0.62 - 1.75 * at[place], 1.500 - 0.360 * at[place] ** 1.08
            spot = self.cover_point(np.array([angle]), np.array([height]), 0.030)[0]
            self.add_rolled_map(f"StrapRoll.{index}", spot + (0.004, 0, 0.036), spot + (-0.004, 0, -0.040), 0.0105, ["chest", "spine"])

    def build_belt_gear(self):
        hold, axis = np.array(MAP_HOLD), np.array(MAP_AXIS) / np.linalg.norm(MAP_AXIS)
        self.add_map_tube("BeltTube", hold - axis * 0.330, hold - axis * 0.085, 0.0330, "tube_pale", self.hip_weights, "open")
        self.add_rolled_map("CarriedMap", hold - axis * 0.200, hold + axis * 0.110, 0.0195, ["map"])
        self.builder.add_tube("CarriedMapTie", [hold + axis * 0.054, hold + axis * 0.064], [0.0210, 0.0210], self.m["rope"], ["map"], 18, rows=4)
        self.add_map_tube("HipTube", (-0.185, 0.030, 0.680), (-0.188, -0.070, 0.985), 0.0300, "tube", self.hip_weights)
        pot = self.torso_point(np.array(-0.62), np.array(0.968), 0.030)
        self.builder.add_tube("Inkwell", [pot - (0, 0, 0.034), pot - (0, 0, 0.026), pot, pot + (0, 0, 0.022), pot + (0, 0, 0.034)], [0.017, 0.024, 0.025, 0.014, 0.0155], self.m["inkwell"], self.hip_weights, 20, rows=18)
        self.builder.add_tube("InkwellStopper", [pot + (0, 0, 0.032), pot + (0, 0, 0.046)], [0.0110, 0.0130], self.m["wood"], self.hip_weights, 14, rows=4)
        self.builder.add_tube("InkwellCord", [pot + (0, 0, 0.026), pot + (0.012, 0.010, 0.048), pot + (0.004, 0.022, 0.066)], [0.0030] * 3, self.m["rope"], ["hips"], 10, rows=14, reference=(1, 0, 0))

    def hip_weights(self, points):
        x, _, z = points.T
        legs = 0.60 * smoothstep(1.00, 0.84, z)
        side = "L" if x.mean() > 0 else "R"
        return {"hips": 1 - legs, f"thigh.{side}": legs}

    def build_staff(self):
        skeleton_grip = np.array([-0.312 - self.arm_shift, -0.115, 0.868])
        top = np.array([0.0, -1.0, 0.0])

        def at(distance):
            bend = 0.010 * np.sin(distance * 4.1 + 0.7) * smoothstep(0.08, 0.30, abs(distance))
            return skeleton_grip + top * distance + np.array([bend, 0, bend * 0.6])

        places = np.array([-STAFF_BELOW_HAND, -0.80, -0.55, -0.25, 0.0, 0.16, 0.30, 0.38, 0.43, STAFF_ABOVE_HAND])
        sizes = [0.0125, 0.0140, 0.0150, 0.0160, 0.0160, 0.0165, 0.0180, 0.0250, 0.0270, 0.0120]
        knots = [(0.22, 1.1), (0.41, 4.0), (0.57, 2.4), (0.30, 5.3), (0.94, 0.8)]

        def bark(t, angle):
            grown = 0.0010 * value_noise(np.cos(angle) * 4 + 8, t * 16 + np.sin(angle) * 4, 6)
            for place, around in knots:
                swing = np.angle(np.exp(1j * (angle - around)))
                grown = grown + 0.0058 * np.exp(-0.5 * (((t - place) / 0.010) ** 2 + (swing / 0.5) ** 2))
            notches = sum(np.exp(-0.5 * ((t - place) / 0.0016) ** 2) for place in np.arange(0.795, 0.885, 0.0095))
            return grown - 0.0026 * notches

        self.builder.add_tube("Staff", [at(place) for place in places], sizes, self.m["wood"], ["grip.R"], 24, bark, rows=300, reference=(0, 0, 1))
        self.builder.add_tube("StaffGrip", [at(-0.075), at(0.0), at(0.075)], [0.0178, 0.0182, 0.0180], self.m["strap"], ["grip.R"], 18, lambda t, a: 0.0010 * np.sin(t * 2 * np.pi * 14 + a), rows=70, reference=(0, 0, 1))
        self.builder.add_tube("StaffFerrule", [at(-STAFF_BELOW_HAND - 0.004), at(-STAFF_BELOW_HAND + 0.010), at(-STAFF_BELOW_HAND + 0.055)], [0.0120, 0.0150, 0.0152], self.m["steel"], ["grip.R"], 18, rows=8, reference=(0, 0, 1))
        for index, (place, length) in enumerate(((0.355, 0.070), (0.345, 0.092))):
            start = at(place) + np.array([0.018 * (-1) ** index, 0, 0])
            self.builder.add_tube(f"StaffTagCord.{index}", [start, start + top * -0.020 + (0.006 * (-1) ** index, 0, 0), start - top * length], [0.0018] * 3, self.m["rope"], ["grip.R"], 8, rows=12, reference=(0, 0, 1))
            tag = [(-0.011, -0.020), (0.011, -0.020), (0.011, 0.016), (0.0, 0.022), (-0.011, 0.016)]
            self.builder.add_plate(f"StaffTag.{index}", tag, 0.0035, start - top * (length + 0.018), (0.3 * (-1) ** index, 0, 1), tuple(top), self.m["tube_pale"], ["grip.R"])


class BrotherIlsenBuilder(HumanoidBuilder):
    def __init__(self):
        super().__init__("BrotherIlsen", Path(__file__).resolve().parent)

    def create_materials(self):
        return IlsenMaterials(self.output_dir / "textures")

    def create_skeleton(self):
        skeleton = HumanoidSkeleton(self.name, shoulder_shift=SHOULDER_SHIFT)
        skeleton.forearm_twist = 0.5
        hold, axis = np.array(MAP_HOLD), np.array(MAP_AXIS) / np.linalg.norm(MAP_AXIS)
        skeleton.add_bone("map", hold, hold + axis * 0.08, "hips")
        return skeleton

    def sculpt(self):
        IlsenHead(self.mesh).build()
        IlsenOutfit(self.mesh).build()

    def create_motions(self):
        return blind_motions()

    def create_falls(self):
        return [Death(self.motions[0], StaffForward())]


if __name__ == "__main__":
    try:
        BrotherIlsenBuilder().build()
    except Exception:
        traceback.print_exc()
        sys.exit(1)
