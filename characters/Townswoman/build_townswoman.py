import sys
import traceback
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from common.modelling.crowdplay import WalkingStyle, folded_hands_attitude
from common.modelling.faces import BigEyes, LongFace
from common.modelling.head import CHIN_HEIGHT, VariedHead
from common.modelling.sculpting import bump, fractal_noise, monotone_curve, smoothstep, superellipse, value_noise
from common.modelling.townsfolk import TownsfolkBuilder, TownsfolkOutfit
from Fisherwoman.build_fisherwoman import OldBerrinHead


class TownswomanHead(VariedHead):
    def __init__(self, builder, variant):
        super().__init__(builder, variant)
        self.stubble = (0.0, 0.0)
        self.neck_size = (0.0465, 0.038, 0.060)
        self.hair_volume, self.hair_shag = 1.50, 0.0010
        self.lip_colour, self.lip_strength = (0.620, 0.310, 0.280), 0.45
        self.blush = 0.14
        self.budgets |= {"Head": 7000, "Hair": 2200}

    def hairline(self, azimuth):
        angles = [0, 16, 32, 48, 60, 69, 77, 86, 93, 99, 112, 125, 150, 180]
        heights = [0.1790, 0.1740, 0.1630, 0.1460, 0.1270, 0.1090, 0.0960, 0.0910, 0.0980, 0.1080, 0.1000, 0.0720, 0.0400, 0.0300]
        return monotone_curve(angles, heights, np.degrees(np.abs(azimuth)))

    def relief(self, x, z):
        ax = np.abs(x)
        out = super().relief(x, z)
        out -= 0.0050 * bump(ax - 0.0270, z - 0.1365, 0.0200, 0.0058)
        out += 0.0030 * bump(ax - 0.0450 - self.cheek_shift()[0], z - 0.0920 - self.cheek_shift()[1], 0.0130, 0.0090)
        return out + 0.0016 * np.clip(1 - (ax / 0.0220) ** 2, 0, 1) * bump(0 * x, z - 0.0460, 1, 0.0080)

    def paint_marks(self, tint, x, azimuth, z, front, scalp):
        ax = np.abs(x)
        shift_x, shift_z = self.cheek_shift()
        tint(front * self.blush * bump(ax - 0.043 - shift_x, z - 0.086 - shift_z, 0.016, 0.012), (0.760, 0.390, 0.330))
        lips = np.clip(1 - (ax / 0.0238) ** 2, 0, 1) * bump(0 * x, z - 0.0475, 1, 0.0077)
        tint(front * self.lip_strength * lips, self.lip_colour)
        tint(front * 0.28 * bump(ax - 0.0318, z - 0.1245, 0.0135, 0.0018), (0.150, 0.100, 0.090))

    def build(self):
        super().build()
        self.build_updo()

    def build_updo(self):
        self.build_bun(np.array([0.0, 0.094, CHIN_HEIGHT + 0.112]), 1.0)

    def build_bun(self, centre, size):

        def coil(t, angle):
            return 0.0030 * np.sin(angle * 5 + t * 26) * np.sin(np.pi * t)

        path = [centre + size * np.array(step) for step in ((0, -0.020, 0.004), (0, -0.008, 0.002), (0, 0.010, 0), (0, 0.024, -0.003), (0, 0.030, -0.004))]
        self.builder.add_tube(f"Updo.{self.variant}.Bun", path, size * np.array([0.018, 0.030, 0.033, 0.022, 0.004]), self.hair, ["head"], 34, coil, rows=34, reference=(1, 0, 0))

    def build_crown_braid(self):
        theta = np.linspace(-np.pi, np.pi, 49)
        turn = np.degrees(np.abs(theta))
        height = monotone_curve([0, 60, 110, 180], [0.2120, 0.1960, 0.1640, 0.1480], turn)
        x, forward = self.surface(theta, height)
        grow = 1 + 0.0135 / np.hypot(x, forward)
        path = self.to_world(x * grow, forward * grow, height + 0.006)

        def plait(t, angle):
            phase = t * np.pi * 34
            return 0.0034 * np.abs(np.sin(phase + angle)) + 0.0022 * np.abs(np.cos(phase - angle)) - 0.0030

        self.builder.add_tube(f"Updo.{self.variant}.Braid", path, [0.0090] * 49, self.hair, ["head"], 18, plait, rows=210, reference=(0, 0, 1))


    def braid_weights(self, points):
        head = smoothstep(1.500, 1.660, points[:, 2])
        return {"head": head, "chest": 1 - head}

    def build_long_braid(self):
        path = np.array([(0.0, 0.088, 1.770), (0.0, 0.116, 1.735), (0.004, 0.124, 1.690), (0.008, 0.128, 1.630), (0.010, 0.142, 1.560), (0.008, 0.162, 1.490), (0.006, 0.174, 1.420)])

        def plait(t, angle):
            phase = t * np.pi * 14
            return 0.0048 * np.abs(np.sin(phase + angle)) + 0.0032 * np.abs(np.cos(phase - angle)) - 0.0036

        self.builder.add_tube(f"Updo.{self.variant}.Long", path, [0.0130, 0.0205, 0.0210, 0.0200, 0.0185, 0.0165, 0.0135], self.hair, self.braid_weights, 24, plait, rows=130)
        end, along = path[-1], np.array([0.0, 0.10, -1.0])
        self.builder.add_tube(f"Updo.{self.variant}.Ribbon", [end - along * 0.005, end + along * 0.009], [0.0155] * 2, self.builder.materials["kerchief"], self.braid_weights, 18, rows=5)
        self.builder.add_tube(f"Updo.{self.variant}.Tuft", [end + along * 0.007, end + along * 0.026, end + along * 0.056], [0.0105, 0.0165, 0.0030], self.hair, self.braid_weights, 20, lambda t, angle: 0.0018 * np.sin(angle * 7), rows=12)


class SeamstressHead(TownswomanHead):
    def __init__(self, builder):
        super().__init__(builder, "1")
        self.cheekbone_form, self.cheek_span = (0.0085, 0.0505, 0.1010, 0.0095, 0.0070), 0.03
        self.skin_tone = np.array([0.770, 0.590, 0.495])
        self.ear_tone = np.array([0.70, 0.480, 0.395])
        self.beard_tone = tuple(self.skin_tone)
        self.hair_dark, self.hair_range = np.array([0.250, 0.135, 0.065]), np.array([0.220, 0.130, 0.070])
        self.scalp_tone, self.brow_tone = (0.330, 0.200, 0.120), (0.290, 0.175, 0.110)
        self.iris_tone = np.array([0.16, 0.26, 0.18])
        self.size = np.array([0.935, 0.930, 0.930])
        self.jowls = -0.150
        self.eye_size, self.eye_gap = 1.20, 0.0020
        self.nose_width, self.nose_out, self.nose_drop = -0.10, -0.0045, -0.0024
        self.mouth_width = 0.02
        self.brow_drop = -0.0045
        self.blush = 0.20
        self.lip_strength = 0.60

    def build_updo(self):
        self.build_crown_braid()
        self.build_long_braid()

    def paint_marks(self, tint, x, azimuth, z, front, scalp):
        super().paint_marks(tint, x, azimuth, z, front, scalp)
        freckles = smoothstep(0.46, 0.70, value_noise(x * 400, z * 400, 61)) * bump(np.abs(x) - 0.022, z - 0.092, 0.026, 0.012)
        tint(front * 0.42 * freckles, (0.520, 0.310, 0.210))


class BakerHead(TownswomanHead):
    def __init__(self, builder):
        super().__init__(builder, "2")
        self.cheekbone_form, self.cheek_span = (0.0055, 0.0440, 0.0890, 0.0160, 0.0130), 0.0
        self.skin_tone = np.array([0.755, 0.565, 0.470])
        self.ear_tone = np.array([0.695, 0.452, 0.357])
        self.beard_tone = tuple(self.skin_tone)
        self.hair_dark, self.hair_range = np.array([0.040, 0.032, 0.030]), np.array([0.065, 0.052, 0.046])
        self.scalp_tone, self.brow_tone = (0.075, 0.055, 0.046), (0.060, 0.043, 0.037)
        self.iris_tone = np.array([0.12, 0.068, 0.034])
        self.neck_size = (0.0520, 0.043, 0.066)
        self.size = np.array([1.000, 0.965, 0.930])
        self.jowls, self.double_chin, self.chin_spread = 0.055, 0.0080, 0.03
        self.eye_size, self.eye_gap = 1.14, 0.0016
        self.nose_width, self.nose_out, self.nose_drop = 0.34, -0.0040, -0.0010
        self.mouth_width, self.mouth_drop = 0.07, 0.0005
        self.brow_drop = -0.0022
        self.lip_colour, self.lip_strength = (0.640, 0.290, 0.270), 0.50

    def build_updo(self):
        self.build_bun(np.array([0.0, 0.034, CHIN_HEIGHT + 0.222]), 1.50)

    def relief(self, x, z):
        ax = np.abs(x)
        out = super().relief(x, z) + 0.0070 * bump(ax - 0.0420, z - 0.0680, 0.0170, 0.0180)
        return out + 0.0028 * np.clip(1 - (ax / 0.0240) ** 2, 0, 1) * np.exp(-0.5 * ((z - 0.0475) / 0.0090) ** 2)


class GrandmotherHead(OldBerrinHead, TownswomanHead):
    def __init__(self, builder):
        super().__init__(builder)
        self.cheekbone_form, self.cheek_span = (0.0080, 0.0470, 0.0955, 0.0120, 0.0080), 0.015
        self.variant = "3"
        self.texture_size = 1024
        self.skin_tone = np.array([0.765, 0.600, 0.520])
        self.ear_tone = np.array([0.69, 0.490, 0.415])
        self.beard_tone = tuple(self.skin_tone)
        self.hair_dark, self.hair_range = np.array([0.600, 0.590, 0.570]), np.array([0.240, 0.235, 0.225])
        self.scalp_tone, self.brow_tone = (0.660, 0.610, 0.570), (0.620, 0.545, 0.490)
        self.iris_tone = np.array([0.20, 0.30, 0.40])
        self.size = np.array([0.985, 0.955, 0.915])
        self.jowls, self.double_chin = 0.030, 0.0060
        self.eye_size, self.eye_gap = 0.96, 0.0010
        self.nose_width, self.nose_out, self.nose_drop = 0.24, -0.0030, 0.0020
        self.mouth_width = -0.04
        self.brow_drop = -0.0010
        self.budgets |= {"Head": 7600, "Hair": 1900}

    def relief(self, x, z):
        return super().relief(x, z) + 0.0052 * bump(np.abs(x) - 0.0430, z - 0.0720, 0.0150, 0.0150)


class FlowerSellerHead(BigEyes, TownswomanHead):
    def __init__(self, builder):
        super().__init__(builder, "4")
        self.colour((0.720, 0.540, 0.440), (0.060, 0.045, 0.040), (0.200, 0.120, 0.050))
        self.size = self.size * (0.955, 0.955, 0.965)
        self.lip_strength = 0.60
        self.beard_tone = tuple(self.skin_tone)


class WidowHead(LongFace, TownswomanHead):
    def __init__(self, builder):
        super().__init__(builder, "5")
        self.colour((0.755, 0.590, 0.505), (0.330, 0.310, 0.295), (0.210, 0.270, 0.300))
        self.size = self.size * (0.985, 0.955, 0.945)
        self.blush, self.lip_strength = 0.06, 0.30
        self.beard_tone = tuple(self.skin_tone)


class HeadCloth(TownswomanHead):
    def __init__(self, builder, name, material):
        super().__init__(builder, "0")
        self.size = np.array([0.985, 0.965, 0.945])
        self.name = name
        self.cloth = builder.materials[material]
        self.edge_heights = [0.1800, 0.1740, 0.1400, 0.0760, 0.0520, 0.0460, 0.0400]
        self.thickness, self.tuck, self.bun = 0.0185, 0.0165, 0.030

    def build(self):
        theta, z = np.meshgrid(self.theta, self.levels)
        x, forward = self.surface(theta, z)
        turn = np.degrees(np.abs(np.arctan2(x, forward)))
        edge = self.edge_height(turn)
        obj = self.add_shell(self.name, self.cover(x, forward, z, turn, edge), z > edge - 0.004, self.cloth, ["head"], np.stack([theta * 4, z * 36], -1))
        self.builder.simplify(obj, 2800)
        self.finish()

    def edge_height(self, turn):
        return monotone_curve([0, 35, 62, 84, 104, 130, 180], self.edge_heights, turn)

    def cover(self, x, forward, z, turn, edge):
        radial = np.stack([x, forward, np.maximum(z - 0.11, 0)], -1)
        radial /= np.linalg.norm(radial, axis=-1, keepdims=True) + 1e-9
        bun = self.bun * smoothstep(85, 170, turn) * np.exp(-0.5 * ((z - 0.122) / 0.044) ** 2)
        ear = 0.0060 * bump(turn - 92, z - 0.105, 18, 0.032)
        gathers = 0.0024 * np.sin(turn * 0.42 + 3.0 * np.sin(z * 24)) * smoothstep(50, 110, turn) * smoothstep(0.20, 0.10, z)
        offset = self.thickness + bun + ear + gathers - self.tuck * smoothstep(0.020, 0.0, z - edge)
        return self.to_world(x + radial[..., 0] * offset, forward + radial[..., 1] * offset, z + radial[..., 2] * offset)

    def rim_points(self, inside):
        theta = np.linspace(-np.pi, np.pi, 221)
        x, forward = self.surface(theta, np.full(221, 0.12))
        for _ in range(4):
            turn = np.degrees(np.abs(np.arctan2(x, forward)))
            height = self.edge_height(turn) + 0.002
            x, forward = self.surface(theta, height)
        return self.cover(x, forward, height, turn, height - inside), turn

    def finish(self):
        raise NotImplementedError


class FolkKerchief(HeadCloth):
    def __init__(self, builder):
        super().__init__(builder, "Kerchief", "kerchief")

    def finish(self):
        rim, _ = self.rim_points(0.006)
        self.builder.add_tube("KerchiefHem", rim, [(0.0062, 0.0062)] * 221, self.cloth, ["head"], 12, lambda t, a: 0.0012 * np.sin(t * 2 * np.pi * 23 + a), rows=240, reference=(0.01, 0.02, 1))
        knot = np.array([0.0, 0.112, 1.672])
        self.builder.add_tube("KerchiefKnot", [knot + (-0.017, -0.006, 0.004), knot, knot + (0.017, -0.006, 0.004)], [0.009, 0.0145, 0.009], self.cloth, ["head"], 18, rows=14)
        for side, drop in ((1, 0.092), (-1, 0.074)):
            along = np.linspace(0, 1, 9)
            middle = np.stack([side * (0.008 + 0.030 * along), 0.114 + 0.020 * np.sin(along * 1.6), 1.670 - drop * along], -1)
            half = 0.006 + 0.018 * along
            strip = np.stack([middle + np.stack([half * across, 0.004 * np.sin(across * 3 + along * 5), 0.010 * across * along], -1) for across in (-1, -0.33, 0.33, 1)], 1)
            tail = self.builder.add_grid(f"KerchiefTail.{side}", strip, self.cloth, ["head"])
            self.builder.apply_modifier(tail, "SOLIDIFY", thickness=0.0025, offset=0)


class LinenCap(HeadCloth):
    def __init__(self, builder):
        super().__init__(builder, "LinenCap", "linen")
        self.edge_heights = [0.1840, 0.1780, 0.1480, 0.0800, 0.0560, 0.0480, 0.0420]
        self.thickness, self.tuck, self.bun = 0.0225, 0.0110, 0.040

    def finish(self):
        rim, turn = self.rim_points(0.010)
        outward = rim - np.array([0, 0.0, CHIN_HEIGHT + 0.10])
        outward /= np.linalg.norm(outward, axis=1)[:, None]
        facing = smoothstep(110, 80, turn)[:, None]
        away = np.stack([np.zeros(221), -np.ones(221), np.zeros(221)], -1) * facing + np.stack([np.zeros(221), np.zeros(221), -np.ones(221)], -1) * (1 - facing)
        wave = np.sin(np.arange(221) * 1.15)[:, None]
        rows = [rim + outward * lift + away * reach + outward * wave * ripple for lift, reach, ripple in ((-0.004, -0.004, 0.0), (0.001, 0.004, 0.0010), (0.003, 0.012, 0.0030), (0.005, 0.019, 0.0048))]
        obj = self.builder.add_grid("LinenCapFrill", np.stack(rows), self.cloth, ["head"])
        self.builder.recalculate(obj)
        self.builder.apply_modifier(obj, "SOLIDIFY", thickness=0.0020, offset=0)


class TownswomanOutfit(TownsfolkOutfit):
    def __init__(self, builder):
        super().__init__(builder)
        self.arm_shift = -0.004
        self.hem = 0.105
        self.belt_height = 1.075
        self.coat_keys = [0.10, 0.30, 0.50, 0.65, 0.80, 0.92, 1.00, 1.08, 1.15, 1.22, 1.32, 1.40, 1.46, 1.505, 1.535, 1.560]
        self.coat_width = [0.300, 0.280, 0.258, 0.240, 0.222, 0.206, 0.190, 0.158, 0.146, 0.150, 0.164, 0.171, 0.166, 0.138, 0.090, 0.060]
        self.coat_front = [0.262, 0.240, 0.214, 0.192, 0.170, 0.152, 0.138, 0.117, 0.110, 0.114, 0.130, 0.131, 0.112, 0.085, 0.062, 0.049]
        self.coat_back = [0.278, 0.256, 0.230, 0.208, 0.186, 0.168, 0.150, 0.113, 0.100, 0.102, 0.112, 0.117, 0.113, 0.099, 0.082, 0.067]
        self.mantle_keys = [1.000, 1.130, 1.270, 1.320, 1.400, 1.470, 1.505, 1.530, 1.556]
        self.mantle_width = [0.300, 0.322, 0.332, 0.328, 0.310, 0.276, 0.234, 0.164, 0.078]
        self.mantle_front = [0.190, 0.190, 0.192, 0.190, 0.180, 0.150, 0.118, 0.088, 0.066]
        self.mantle_back = [0.188, 0.166, 0.158, 0.156, 0.148, 0.134, 0.120, 0.102, 0.080]

    def coat_weights(self, points):
        weights = super().coat_weights(points)
        for label in "LR":
            spared = 0.35 * weights[f"shin.{label}"]
            weights[f"shin.{label}"] = weights[f"shin.{label}"] - spared
            weights[f"thigh.{label}"] = weights[f"thigh.{label}"] + spared
        return weights

    def torso_point(self, theta, z, lift=0.0):
        point = super().torso_point(theta, z, lift)
        facing = smoothstep(0.1, 0.5, np.cos(theta))
        shape = 0.014 * bump(np.abs(point[..., 0]) - 0.062, z - 1.366, 0.048, 0.045) - 0.004 * np.exp(-0.5 * ((z - 1.292) / 0.013) ** 2) * smoothstep(0.13, 0.08, np.abs(point[..., 0]))
        return point - np.stack([0 * shape, shape * facing, 0 * shape], -1)

    def build(self):
        self.build_chemise()
        self.build_dress()
        self.build_lacing()
        self.girdle("Belt", self.belt_height, 0.0110, 0.0085)
        self.build_pouch(-0.95, (0.034, 0.022, 0.085))
        for side, label in ((1, "L"), (-1, "R")):
            self.build_sleeve(side, label)
            self.build_hand(side, label)
            self.build_shoe(side, label, 0.200, self.m["boots"])
        self.build_stockings()
        self.build_apron()
        self.build_shawl()

    def neckline(self, theta):
        return monotone_curve([0, 0.45, 0.85, 1.40, 2.30, np.pi], [1.432, 1.440, 1.505, 1.534, 1.532, 1.522], np.abs(theta))

    def skirt_folds(self, theta, z):
        loose = smoothstep(1.04, 0.45, z)
        pleats = 0.0190 * np.sin(theta * 13 + 1.1 * np.sin(theta * 3)) * loose
        gathers = 0.0030 * np.sin(theta * 26 + 1.5 * np.sin(theta * 4)) * np.exp(-0.5 * ((z - 1.030) / 0.032) ** 2)
        bodice = 0.0016 * np.sin(z * 120 + 2.0 * np.sin(theta * 2)) * np.exp(-0.5 * ((z - 1.150) / 0.040) ** 2)
        return pleats + gathers + bodice

    def build_chemise(self):
        theta, z = np.meshgrid(np.linspace(-np.pi, np.pi, 81), np.linspace(1.360, 1.558, 18))
        gathers = 0.0020 * np.sin(theta * 30) * smoothstep(1.40, 1.52, z)
        self.builder.recalculate(self.builder.add_grid("Chemise", self.torso_point(theta, z, -0.0035 + gathers), self.m["linen"], ["chest", "neck"], self.cloth_uv(theta, z)))
        around = np.linspace(-np.pi, np.pi, 73)
        x, forward = superellipse(around, 0.070, 0.058, 0.076, 2.0)
        rim = np.stack([x, 0.006 - forward, 1.562 - 0.014 * np.cos(around)], -1)
        self.builder.add_tube("ChemiseRim", rim, [(0.0085, 0.0062)] * 73, self.m["linen"], ["chest", "neck"], 14, lambda t, a: 0.0018 * np.sin(t * 2 * np.pi * 36), rows=190, reference=(0, 0, 1))

    def build_dress(self):
        theta, rise = np.meshgrid(np.linspace(-np.pi, np.pi, 131), np.linspace(0, 1, 60))
        z = self.hem + (self.neckline(theta) - self.hem) * rise
        points = self.torso_point(theta, z, 0.0030 + self.skirt_folds(theta, z))
        self.finish_cloth(self.builder.add_grid("Dress", points, self.m["dyed"], self.coat_weights, self.cloth_uv(theta, z)), 0.0040)
        around = np.linspace(-np.pi, np.pi, 131)
        for name, edge, size in (("DressHem", np.full(131, self.hem + 0.004), 0.0048), ("DressNeck", self.neckline(around), 0.0038)):
            rim = self.torso_point(around, edge, 0.0040 + self.skirt_folds(around, edge))
            self.builder.add_tube(name, rim, [size] * 131, self.m["second"], self.coat_weights, 10, rows=230, reference=(0.01, 0.02, 1))

    def build_lacing(self):
        across, rise = np.meshgrid(np.linspace(-1, 1, 11), np.linspace(0, 1, 22))
        z = 1.112 + (1.428 - 1.112) * rise
        panel = self.torso_point(across * (0.12 + 0.16 * rise), z, 0.0052)
        self.finish_cloth(self.builder.add_grid("Stomacher", panel, self.m["second"], self.coat_weights, np.stack([across * 2, z * 13], -1)), 0.0030)
        heights = np.linspace(1.135, 1.405, 8)
        for index, height in enumerate(heights):
            turn = 0.145 + 0.155 * (height - 1.112) / 0.316
            rise = 0.012 * (-1) ** index
            path = [self.torso_point(np.array(turn * share), np.array(height + rise * share), 0.0105) for share in (-1, -0.5, 0, 0.5, 1)]
            self.builder.add_tube(f"Lace.{index}", path, [0.0023] * 5, self.m["rope"], self.coat_weights, 8, rows=14, reference=(0, 0, 1))
            for sign in (-1, 1):
                spot = path[-1 if sign > 0 else 0]
                self.builder.add_stud(f"Eyelet.{index}.{sign}", spot, self.normal_at(self.torso_point, sign * turn, float(height)), 0.0036, self.m["horn"], self.coat_weights)

    def build_sleeve(self, side, label):
        linen = [(0.046, 0.050), (0.050, 0.054), (0.053, 0.057), (0.054, 0.058), (0.053, 0.057), (0.046, 0.050)]
        end, along = self.add_sleeve(f"LinenSleeve.{label}", side, label, 0.36, 0.93, linen, self.m["linen"], 2.0)
        self.add_band(f"LinenCuff.{label}", end + along * 0.008, along, 0.015, (0.0385, 0.0430), self.m["linen"], [f"forearm.{label}"])
        wool = [(0.043, 0.050), (0.049, 0.054), (0.054, 0.058), (0.056, 0.060), (0.0575, 0.0615), (0.0585, 0.0625)]
        end, along = self.add_sleeve(f"DressSleeve.{label}", side, label, 0.0, 0.50, wool, self.m["dyed"], 2.0)
        self.add_band(f"DressSleeveHem.{label}", end, along, 0.010, (0.0615, 0.0655), self.m["second"], [f"upper_arm.{label}", f"forearm.{label}"])

    def build_stockings(self):
        for side, label in ((1, "L"), (-1, "R")):
            path = [(side * 0.108, -0.005, 0.600), (side * 0.116, -0.004, 0.480), (side * 0.121, 0.010, 0.370), (side * 0.127, 0.020, 0.170)]
            self.builder.add_tube(f"Stocking.{label}", path, [(0.058, 0.062), (0.050, 0.056), (0.050, 0.058), (0.040, 0.045)], self.m["trousers"], [f"thigh.{label}", f"shin.{label}"], 24, rows=28)

    def build_apron(self):
        linen = self.m["apron_linen"]
        across, rise = np.meshgrid(np.linspace(-1, 1, 65), np.linspace(0, 1, 34))
        hem = 0.300 + 0.016 * np.abs(across) ** 4
        z = hem + (1.072 - hem) * rise
        theta = across * (0.62 + 0.22 * smoothstep(0.0, 0.25, 1 - rise))
        gathers = 0.0045 * np.sin(across * 34) * smoothstep(0.55, 1.0, rise)
        points = self.torso_point(theta, z, 0.0165 + 0.0060 * (1 - rise) + self.skirt_folds(theta, z) + gathers)
        self.finish_cloth(self.builder.add_grid("Apron", points, linen, self.coat_weights, self.cloth_uv(theta, z)), 0.0030)
        self.builder.add_tube("ApronHem", points[0], [0.0034] * 65, linen, self.coat_weights, 8, rows=110, reference=(0, 0, 1))
        around = np.linspace(-np.pi, np.pi, 72, endpoint=False)
        band = np.stack([self.torso_point(around, np.full(72, height), lift) for height, lift in ((1.058, 0.010), (1.058, 0.0215), (1.094, 0.0185), (1.094, 0.008))])
        self.builder.recalculate(self.builder.add_grid("ApronBand", band, linen, self.coat_weights, wrap=True))
        knot = self.torso_point(np.array(np.pi), np.array(1.076), 0.026)
        self.builder.add_tube("ApronKnot", [knot + (-0.013, 0, 0), knot, knot + (0.013, 0, 0)], [0.007, 0.012, 0.007], linen, self.coat_weights, 14, rows=10, reference=(0, 0, 1))
        for side in (1, -1):
            loop = [knot, knot + (side * 0.034, 0.010, 0.016), knot + (side * 0.062, 0.006, -0.002), knot + (side * 0.034, 0.010, -0.016), knot]
            self.builder.add_tube(f"ApronBow.{side}", loop, [(0.0085, 0.0026)] * 5, linen, ["hips"], 10, rows=26, reference=(0, 1, 0.1))
            fall = [knot, self.torso_point(np.array(np.pi - side * 0.10), np.array(0.980), 0.034), self.torso_point(np.array(np.pi - side * 0.14), np.array(0.840), 0.040)]
            self.builder.add_tube(f"ApronTail.{side}", fall, [(0.0110, 0.0026), (0.0130, 0.0026), (0.0150, 0.0026)], linen, self.coat_weights, 10, rows=20, reference=(0, 1, 0.1))

    def shawl_edge(self, theta):
        back = np.exp(-(((np.abs(theta - np.pi)) / 0.80) ** 2))
        front = smoothstep(0.75, 0.15, np.minimum(theta, 2 * np.pi - theta))
        return 1.285 - 0.215 * back - 0.085 * front

    def build_shawl(self):
        wool = self.m["over"]
        self.add_shoulder_cloth("Shawl", wool, self.shawl_edge, (0.0, 0.0))
        turns = np.linspace(0.03, 2 * np.pi - 0.03, 63)
        low = self.shawl_edge(turns)
        rng = np.random.default_rng(6)
        for index, (turn, height) in enumerate(zip(turns, low)):
            top = self.mantle_point(np.array(turn), np.array(height), 0.0060 * np.sin(turn * 8 + 1.4 * np.sin(turn * 2)) - 0.002)
            sway = rng.uniform(-0.006, 0.006, 2)
            self.builder.add_tube(f"ShawlFringe.{index}", [top + (0, 0, 0.004), top + (sway[0], sway[1] * 0.5, -0.022), top + (sway[0] * 1.6, sway[1], -0.044)], [0.0030, 0.0040, 0.0020], wool, self.arm_cover_weights, 10, rows=7)
        theta = np.linspace(-np.pi, np.pi, 45)
        x, forward = superellipse(theta, 0.086, 0.074, 0.098, 2.1)
        roll = np.stack([x, 0.008 - forward, 1.552 - 0.030 * np.cos(theta)], -1)
        self.builder.add_tube("ShawlRoll", roll, [(0.0200, 0.0120)] * 45, wool, ["chest"], 24, lambda t, a: 0.0040 * np.sin(a * 3 + 2.5 * np.sin(t * 2 * np.pi * 2)) + 0.0022 * np.sin(t * 2 * np.pi * 9 + a), rows=100, reference=(0, 0, 1))
        pin = self.mantle_point(np.array(0.0), np.array(1.425), 0.012)
        self.builder.add_stud("ShawlPin", pin, (0, -1, 0.3), 0.0135, self.m["horn"], ["chest"])


class TownswomanBuilder(TownsfolkBuilder):
    def __init__(self):
        super().__init__("Townswoman", Path(__file__).resolve().parent, ("Kerchief", "LinenCap"), ("Apron", "Shawl"))
        self.separate_groups = (*self.separate_groups, *(f"Updo.{face}" for face in self.faces))

    def create_materials(self):
        library = super().create_materials()
        library.items["kerchief"] = library.make_cloth("FolkKerchief", (0.590, 0.350, 0.270), 47)
        return library

    def bake_passes(self):
        updos = [self.part(f"Updo.{face}") for face in self.faces]
        passes = [([mesh for mesh in meshes if mesh not in updos], [*hidden, *updos]) for meshes, hidden in super().bake_passes()]
        return passes + [([updo], [other for other in self.swappable_parts() if other.name != f"{self.name}_Hair.{face}" and other is not updo]) for face, updo in zip(self.faces, updos)]

    def swappable_parts(self):
        return [self.part(name) for name in self.separate_groups]

    def shoulder_shift(self):
        return -0.004

    def sculpt(self):
        for head in (SeamstressHead, BakerHead, GrandmotherHead, FlowerSellerHead, WidowHead):
            head(self.mesh).build()
        FolkKerchief(self.mesh).build()
        LinenCap(self.mesh).build()
        TownswomanOutfit(self.mesh).build()

    def calm_attitude(self):
        return folded_hands_attitude()

    def walking_style(self):
        return WalkingStyle("", 0.76, 0.55)


if __name__ == "__main__":
    try:
        TownswomanBuilder().build()
    except Exception:
        traceback.print_exc()
        sys.exit(1)
