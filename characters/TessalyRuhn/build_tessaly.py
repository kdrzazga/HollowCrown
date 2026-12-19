import sys
import traceback
from pathlib import Path

import bmesh
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from common.modelling.cape import Cape
from common.modelling.character import HumanoidBuilder
from common.modelling.dealplay import PASS_AXIS, PASS_HOLD, PASS_KNUCKLES, SEAL_HOOK, SealRing, deal_motions
from common.modelling.head import CHIN_HEIGHT, VariedHead
from common.modelling.outfit import Outfit
from common.modelling.sculpting import MaterialLibrary, bump, fractal_noise, monotone_curve, smoothstep, superellipse, value_noise
from common.modelling.skeleton import HumanoidSkeleton

SHOULDER_SHIFT = -0.006
OLIVE_SKIN = np.array([0.590, 0.410, 0.305])


def unit(vector):
    return np.asarray(vector, float) / np.linalg.norm(vector)


class TessalyMaterials(MaterialLibrary):
    def define(self):
        return super().define() | {
            "doublet": self.make_cloth("CharcoalWool", (0.185, 0.182, 0.200), 17),
            "panel": self.make_cloth("PlumPanel", (0.300, 0.120, 0.225), 19),
            "cape": self.make_cloth("PlumCape", (0.355, 0.135, 0.265), 27),
            "lining": self.make_cloth("CapeLining", (0.480, 0.400, 0.430), 31),
            "linen": self.make_cloth("ShirtLinen", (0.700, 0.660, 0.590), 21),
            "trousers": self.make_cloth("SootWool", (0.140, 0.135, 0.145), 23),
            "boots": self.make("SoftBoots", (0.050, 0.032, 0.026), 0.55, normal=self.leather_normal),
            "gloves": self.make("GloveKid", (0.045, 0.038, 0.042), 0.55, normal=self.leather_normal),
            "pouch": self.make("PouchLeather", (0.135, 0.070, 0.042), 0.52, normal=self.leather_normal),
            "pouch_dark": self.make("PouchDark", (0.060, 0.040, 0.034), 0.50, normal=self.leather_normal),
            "brass": self.make("Brass", (0.560, 0.380, 0.140), 0.34, metallic=0.95),
            "iron": self.make("RingIron", (0.150, 0.150, 0.160), 0.45, metallic=0.9),
            "silver": self.make("SealSilver", (0.620, 0.610, 0.580), 0.30, metallic=1.0),
            "wood": self.make("SealBoxwood", (0.300, 0.165, 0.075), 0.50),
            "ebony": self.make("SealEbony", (0.030, 0.022, 0.020), 0.35),
            "wax": self.make("SealingWax", (0.270, 0.010, 0.012), 0.50),
            "paper": self.make_cloth("PassPaper", (0.760, 0.690, 0.540), 41),
            "feather": self.make_cloth("QuillFeather", (0.780, 0.750, 0.690), 43),
            "body_skin": self.make("BodySkin", (0.4, 0.28, 0.2), 0.58, colour_map=self.make_stained_skin()),
        }

    def make_stained_skin(self):
        ys, xs = np.mgrid[0:256, 0:256] / 256
        stain = smoothstep(0.10, 0.30, fractal_noise(xs * 14, ys * 14, 4, 29))[..., None] * 0.40
        return self.save_image("body_skin_colour", OLIVE_SKIN * (1 - stain) + np.array([0.060, 0.045, 0.075]) * stain)


class TessalyHead(VariedHead):
    def __init__(self, builder):
        super().__init__(builder, "")
        self.texture_size = 2048
        self.skin_tone = OLIVE_SKIN
        self.ear_tone = np.array([0.545, 0.350, 0.260])
        self.hair_dark, self.hair_range = np.array([0.110, 0.045, 0.035]), np.array([0.210, 0.090, 0.055])
        self.scalp_tone, self.brow_tone, self.beard_tone = (0.170, 0.080, 0.060), (0.135, 0.070, 0.055), tuple(OLIVE_SKIN)
        self.stubble = (0.0, 0.0)
        self.hair_volume, self.hair_shag, self.hair_floor = 1.30, 0.0050, -0.010
        self.iris_tone = np.array([0.340, 0.215, 0.070])
        self.neck_size = (0.0460, 0.038, 0.058)
        self.size = np.array([0.965, 0.935, 0.925])
        self.jowls = -0.135
        self.eye_size, self.eye_gap = 1.16, 0.0022
        self.nose_width, self.nose_out, self.nose_drop = -0.12, -0.0060, -0.0034
        self.mouth_width, self.mouth_drop = 0.02, 0.0006
        self.brow_drop = -0.0040
        self.budgets |= {"Head": 13000, "Hair": 4200, "Ear": 700, "Eye": 600}

    def hairline(self, azimuth):
        turn = np.degrees(np.abs(azimuth))
        tucked = monotone_curve([0, 16, 32, 48, 60, 69, 77, 86, 93, 99, 112, 125, 150, 180], [0.1700, 0.1740, 0.1700, 0.1560, 0.1380, 0.1200, 0.1040, 0.0960, 0.1080, 0.1230, 0.1080, 0.0700, 0.0200, 0.0060], turn)
        loose = monotone_curve([0, 16, 32, 48, 58, 66, 76, 90, 120, 150, 180], [0.1700, 0.1640, 0.1540, 0.1380, 0.1180, 0.0900, 0.0560, 0.0340, 0.0160, 0.0080, 0.0060], turn)
        return np.where(azimuth > 0, tucked, loose)

    def relief(self, x, z):
        ax = np.abs(x)
        out = super().relief(x, z)
        out -= 0.0050 * bump(ax - 0.0270, z - 0.1365, 0.0200, 0.0058)
        out += 0.0046 * bump(ax - 0.0460, z - 0.0930, 0.0120, 0.0080)
        out -= 0.0032 * bump(ax - 0.0430, z - 0.0620, 0.0120, 0.0130)
        out += 0.0030 * bump(ax, z - 0.0820, 0.0075, 0.0050)
        out += 0.0026 * np.clip(1 - (ax / 0.0220) ** 2, 0, 1) * bump(0 * x, z - 0.0440, 1, 0.0070)
        out -= 0.0024 * bump(x - 0.0270, z - 0.0505, 0.0030, 0.0040)
        return out + 0.0030 * bump(ax, z - 0.0150, 0.0090, 0.0080)

    def paint_marks(self, tint, x, azimuth, z, front, scalp):
        ax = np.abs(x)
        speckle = smoothstep(0.42, 0.62, value_noise(x * 330, z * 330, 19)) * np.clip(bump(ax - 0.030, z - 0.0930, 0.018, 0.0110) + bump(ax, z - 0.0960, 0.012, 0.0100), 0, 1)
        tint(front * 0.50 * speckle, (0.480, 0.280, 0.190))
        lips = np.clip(1 - (ax / 0.0240) ** 2, 0, 1) * bump(0 * x, z - 0.0475, 1, 0.0078)
        tint(front * 0.60 * lips, (0.700, 0.270, 0.260))
        tint(front * 0.60 * np.exp(-0.5 * (((x - 0.0262) / 0.0030) ** 2 + ((z - 0.0500 - (x - 0.0262) * 0.5) / 0.0008) ** 2)), (0.30, 0.14, 0.12))
        tint(front * 0.34 * bump(ax - 0.0320, z - 0.1245, 0.0140, 0.0020), (0.120, 0.080, 0.085))
        tint(front * 0.85 * smoothstep(1.2, 0.8, np.hypot(x - 0.0440, z - 0.0560) / 0.0016), (0.140, 0.080, 0.070))

    def build_ear(self, side):
        if side > 0:
            super().build_ear(side)

    def build(self):
        super().build()
        next(node for node in self.hair.node_tree.nodes if node.type == "BSDF_PRINCIPLED").inputs["Roughness"].default_value = 0.78
        self.build_curls()
        self.build_quill()
        self.build_earring()

    def lock_point(self, turn, height, lift):
        theta = np.radians(turn)
        x, forward = self.surface(np.array(theta), np.array(height))
        reach = np.hypot(x, forward)
        return self.to_world(np.array(x * (1 + lift / reach)), np.array(forward * (1 + lift / reach)), np.array(height))

    def build_curls(self):
        rng = np.random.default_rng(12)
        falls = [(turn, 0.150, 0.026) for turn in np.linspace(-62, -180, 13)] + [(turn, 0.142, 0.018) for turn in np.linspace(124, 176, 6)]
        falls += [(turn, 0.196, 0.072) for turn in np.linspace(-58, -170, 9)] + [(-46, 0.186, 0.102), (-34, 0.198, 0.128), (118, 0.178, 0.060)]
        for index, (turn, top, bottom) in enumerate(falls):
            at = np.linspace(0, 1, 15)
            phase, coils = rng.uniform(0, 6.28), rng.uniform(1.5, 2.1)
            bottom = bottom + rng.uniform(-0.012, 0.010)
            size = rng.uniform(0.0082, 0.0108)
            swing = 5.0 * np.sin(at * coils * 2 * np.pi + phase) * smoothstep(0.0, 0.3, at)
            lift = 0.0080 + 0.0110 * np.sin(at * np.pi * 0.62) + 0.0050 * np.cos(at * coils * 2 * np.pi + phase) * at
            path = np.array([self.lock_point(turn + aside, top + (bottom - top) * share, out) for share, aside, out in zip(at, swing, lift)])
            radii = size * np.interp(at, [0, 0.15, 0.6, 0.9, 1], [0.35, 0.95, 1.10, 0.70, 0.12])

            def strands(t, angle, phase=phase):
                return 0.0016 * np.sin(angle * 5 + t * 9 + phase) + 0.0009 * np.sin(angle * 11 - t * 14)

            self.builder.add_tube(f"Hair..Curl.{index}", path, radii, self.hair, ["head"], 14, strands, rows=34, reference=(0.3, 0.2, 1))

    def build_quill(self):
        start, finish = np.array([0.0790, -0.026, CHIN_HEIGHT + 0.1290]), np.array([0.0980, 0.150, CHIN_HEIGHT + 0.2000])
        at = np.linspace(0, 1, 24)
        shaft = start + (finish - start) * at[:, None] + np.stack([0.010 * np.sin(at * np.pi), 0 * at, -0.010 * np.sin(at * np.pi)], -1)
        self.builder.add_tube("QuillShaft", shaft[::3], np.linspace(0.0024, 0.0012, 8), self.builder.materials["feather"], ["head"], 8, rows=24, reference=(1, 0, 0))
        across = np.linspace(-1, 1, 9)
        width = 0.0165 * smoothstep(0.30, 0.46, at) * smoothstep(1.04, 0.86, at)
        upward = unit(np.cross(unit(finish - start), (1, 0, 0)))
        vane = shaft[:, None] + upward * (width[:, None] * across * np.where(across > 0, 1.0, 0.6))[..., None]
        vane = vane + unit(finish - start) * (0.016 * np.abs(across) * (width[:, None] > 0.002))[..., None]
        vane[..., 0] += 0.0016 * np.sin(at * 60)[:, None] * np.abs(across) + 0.004 * across**2
        obj = self.builder.add_grid("QuillVane", vane[6:], self.builder.materials["feather"], ["head"])
        self.builder.apply_modifier(obj, "SOLIDIFY", thickness=0.0012, offset=0)

    def build_earring(self):
        turn = np.linspace(0, 2 * np.pi, 17)
        centre = np.array([0.0765, 0.0100, CHIN_HEIGHT + 0.0600])
        hoop = centre + np.stack([0 * turn, 0.0085 * np.sin(turn), 0.0105 * np.cos(turn)], -1)
        self.builder.add_tube("EarHoop", hoop, [0.0013] * 17, self.builder.materials["brass"], ["head"], 8, rows=40, reference=(1, 0, 0))


class TessalyOutfit(Outfit):
    def __init__(self, builder):
        super().__init__(builder, None)
        self.arm_shift = SHOULDER_SHIFT
        self.leg_bulk = 1.00
        self.hand_material = "gloves"
        self.cape_bones = None

    def torso_point(self, theta, z, lift=0.0):
        keys = [0.90, 0.98, 1.06, 1.14, 1.22, 1.32, 1.40, 1.46, 1.505, 1.535, 1.560]
        inflate = 0.004 + lift
        width = monotone_curve(keys, [0.180, 0.177, 0.152, 0.137, 0.144, 0.160, 0.168, 0.166, 0.138, 0.088, 0.058], z) + inflate
        front = monotone_curve(keys, [0.114, 0.114, 0.101, 0.096, 0.106, 0.128, 0.133, 0.113, 0.085, 0.060, 0.047], z) + inflate
        back = monotone_curve(keys, [0.130, 0.132, 0.104, 0.092, 0.095, 0.108, 0.114, 0.111, 0.098, 0.081, 0.066], z) + inflate
        x, forward = superellipse(theta, width, front, back, 2.3)
        facing = smoothstep(0.1, 0.5, np.cos(theta))
        shape = 0.012 * bump(np.abs(x) - 0.060, z - 1.368, 0.047, 0.044) - 0.004 * np.exp(-0.5 * ((z - 1.296) / 0.013) ** 2) * smoothstep(0.13, 0.08, np.abs(x))
        return np.stack([x, -(forward + shape * facing), np.broadcast_to(z, x.shape)], -1)

    def cape_point(self, along, around):
        keys = np.array([0, 0.04, 0.09, 0.13, 0.17, 0.22, 0.31, 0.43, 0.57, 0.77, 1.0])
        z = monotone_curve(keys, [1.545, 1.532, 1.508, 1.480, 1.450, 1.415, 1.350, 1.275, 1.195, 1.095, 0.995], along)
        width = monotone_curve(keys, [0.078, 0.118, 0.172, 0.198, 0.222, 0.236, 0.246, 0.254, 0.264, 0.282, 0.306], along)
        front = monotone_curve(keys, [0.066, 0.092, 0.118, 0.130, 0.132, 0.132, 0.132, 0.132, 0.132, 0.134, 0.138], along)
        back = monotone_curve(keys, [0.096, 0.112, 0.130, 0.142, 0.152, 0.158, 0.164, 0.172, 0.184, 0.204, 0.230], along)
        reach = monotone_curve(keys, [2.64, 2.62, 2.50, 1.90, 1.40, 1.24, 1.16, 1.14, 1.14, 1.16, 1.20], along)
        power = monotone_curve(keys, [2.2, 2.3, 2.4, 2.6, 2.8, 2.8, 2.8, 2.7, 2.6, 2.5, 2.3], along)
        x, forward = superellipse(np.pi + reach * around, width, front, back, power)
        drape = smoothstep(0.16, 1.0, along)
        wave = np.sin(around * 14 + 0.9 * np.sin(around * 4 + along * 1.5))
        folds = (0.020 * np.sign(wave) * np.abs(wave) ** 0.8 + 0.006 * np.sin(around * 31 + 1.1 + along * 2)) * drape
        scale = 1 + (folds + 0.003 * np.sin(around * 24 + 0.6) * smoothstep(0.07, 0.16, along) * (1 - drape)) / 0.24
        return np.stack([x * scale, -forward * scale, z + 0.008 * np.sin(around * 14 + 0.4) * smoothstep(0.85, 1.0, along) - 0.035 * smoothstep(0.55, 0.0, np.abs(around)) * smoothstep(0.5, 1.0, along)], -1)

    def build(self):
        self.build_shirt()
        self.build_doublet()
        self.build_peplum()
        self.add_belt("Belt.0", 1.128, 0.013, 0.007)
        self.add_buckle("0", 0.0, 1.128, 0.007, 0.020)
        self.add_belt("Belt.1", 1.012, 0.021, 0.014)
        self.add_buckle("1", 0.0, 1.012, 0.014, 0.029)
        self.build_cape()
        self.build_bandolier()
        for side, label in ((1, "L"), (-1, "R")):
            self.build_arm(side, label)
            self.build_hand(side, label)
            self.build_leg(side, label)
        self.build_pouches()
        self.build_seal_ring()
        self.build_pocket()
        self.build_pass()

    def build_shirt(self):
        theta, rise = np.meshgrid(np.linspace(-np.pi, np.pi, 97), np.linspace(0, 1, 12))
        ruffle = (0.0060 * np.sin(theta * 22 + 1.5 * np.sin(theta * 3))) * smoothstep(0.35, 1.0, rise)
        spread = 0.004 + 0.015 * rise**2 + ruffle
        x, forward = superellipse(theta, 0.062 + spread, 0.053 + spread, 0.072 + spread, 2.0)
        points = np.stack([x, -(forward - 0.008 * (1 - rise)), 1.520 + rise * (0.064 + 0.010 * (1 - np.cos(theta)))], -1)
        obj = self.builder.add_grid("ShirtCollar", points, self.m["linen"], ["chest", "neck"], np.stack([theta * 2, rise], -1))
        self.builder.recalculate(obj)
        self.builder.apply_modifier(obj, "SOLIDIFY", thickness=0.0030, offset=0)
        theta, z = np.meshgrid(np.linspace(-np.pi, np.pi, 73), np.linspace(1.40, 1.558, 12))
        self.builder.recalculate(self.builder.add_grid("Shirt", self.torso_point(theta, z, -0.0015), self.m["linen"], self.torso_bones, np.stack([theta * 2, z * 13], -1)))

    def doublet_top(self, theta):
        return 1.520 - 0.062 * np.exp(-((theta / 0.26) ** 2)) - 0.006 * np.cos(theta)

    def build_doublet(self):
        theta, rise = np.meshgrid(np.linspace(-np.pi, np.pi, 113), np.linspace(0, 1, 62))
        z = 0.990 + (self.doublet_top(theta) - 0.990) * rise
        turn = np.abs(theta)
        seams = sum(np.exp(-0.5 * ((turn - place) / 0.016) ** 2) for place in (0.17, 0.66, 1.75))
        wrinkles = 0.0018 * np.sin(z * 130 + 2.0 * np.sin(theta * 2)) * np.exp(-0.5 * ((z - 1.150) / 0.040) ** 2)
        obj = self.builder.add_grid("Doublet", self.torso_point(theta, z, 0.0035 - 0.0022 * seams + wrinkles), self.m["doublet"], self.torso_bones, np.stack([theta / np.pi * 6, z * 13], -1))
        centre = theta[0]
        obj.data.materials.append(self.m["panel"])
        for polygon in obj.data.polygons:
            column = polygon.index % (len(centre) - 1)
            polygon.material_index = int(abs(centre[column] + centre[column + 1]) / 2 < 0.17)
        self.finish_cloth(obj, 0.0040)
        around = np.linspace(-np.pi, np.pi, 81)
        rim = self.torso_point(around, self.doublet_top(around), 0.0050)
        self.builder.add_tube("DoubletRim", rim, [0.0034] * 81, self.m["panel"], self.torso_bones, 8, rows=150, reference=(0.01, 0.02, 1))
        for index, height in enumerate(np.linspace(1.165, 1.430, 8)):
            ends = [self.torso_point(np.array(sign * 0.175), np.array(height + sign * 0.010 * (-1) ** index), 0.0070) for sign in (-1, 1)]
            middle = self.torso_point(np.array(0.0), np.array(height), 0.0085)
            self.builder.add_tube(f"Lace.{index}", [ends[0], middle, ends[1]], [0.0022] * 3, self.m["strap"], self.torso_bones, 8, rows=12, reference=(0, 0, 1))
            for sign, end in zip((-1, 1), ends):
                self.builder.add_stud(f"Eyelet.{index}.{sign}", end, self.normal_at(self.torso_point, sign * 0.175, float(height)), 0.0036, self.m["brass"], self.torso_bones)

    def build_peplum(self):
        for name, centre, width, length in (("PeplumFrontL", 0.72, 0.66, 0.150), ("PeplumFrontR", -0.72, 0.66, 0.150), ("PeplumBack", np.pi, 1.66, 0.170)):
            across, fall = np.meshgrid(np.linspace(-1, 1, 37), np.linspace(0, 1, 12))
            theta = centre + across * width
            spread = fall**0.8
            x, forward = superellipse(theta, 0.188 + 0.032 * spread, 0.122 + 0.036 * spread, 0.140 + 0.030 * spread, 2.35)
            wave = 1 + 0.020 * spread * np.sin(theta * 13)
            points = np.stack([x * wave, -forward * wave, 1.012 - fall * length * (1 - 0.14 * np.abs(across) ** 3)], -1)
            self.finish_cloth(self.builder.add_grid(name, points, self.m["doublet"], self.skirt_weights, np.stack([theta * 2, points[..., 2] * 13], -1)), 0.0035)
            edge = np.concatenate([points[:, 0], points[-1, 1:-1], points[::-1, -1]])
            self.builder.add_tube(f"{name}Hem", edge, [0.0030] * len(edge), self.m["panel"], self.skirt_weights, 8, rows=90, reference=(0.03, 0.02, 1))

    def build_cape(self):
        along = np.r_[np.linspace(0, 0.22, 20, endpoint=False), np.linspace(0.22, 1, 30)]
        grid_around, grid_along = np.meshgrid(np.linspace(-1, 1, 111), along)
        points = self.cape_point(grid_along, grid_around)
        obj = self.builder.add_grid("ShortCape", points, self.m["cape"], self.cape_bones)
        self.face_outward(obj)
        obj.data.materials.append(self.m["lining"])
        self.builder.apply_modifier(obj, "SOLIDIFY", thickness=0.005, offset=-1, material_offset=1)
        for name, edge, reference in (("Right", points[::2, 0], (0, 1, 0)), ("Left", points[::2, -1], (0, 1, 0)), ("Hem", points[-1, ::2], (0, 0, 1))):
            self.builder.add_tube(f"ShortCape{name}", edge, [0.0038] * len(edge), self.m["doublet"], self.cape_bones, 8, rows=120, reference=reference)
        rise, around = np.meshgrid(np.linspace(0, 1, 12), np.linspace(-1, 1, 71), indexing="ij")
        theta = np.pi + around * (np.pi - 0.55)
        flare = 0.004 + 0.030 * rise**1.4
        x, forward = superellipse(theta, 0.084 + flare, 0.072 + flare, 0.100 + flare, 2.1)
        collar = np.stack([x, -forward, 1.532 + 0.050 * np.sin(rise * 2.0) - 0.010 * np.cos(theta) * 1.0], -1)
        obj = self.builder.add_grid("ShortCapeCollar", collar, self.m["cape"], ["chest"])
        self.builder.recalculate(obj)
        self.face_outward(obj)
        self.builder.apply_modifier(obj, "SOLIDIFY", thickness=0.006, offset=-1)
        angles = np.linspace(-0.56, 0.56, 9)
        cord = np.array([self.torso_point(np.array(a), np.array(1.478 - 0.016 * (1 - (a / 0.56) ** 2)), 0.014) for a in angles])
        self.builder.add_tube("CapeCord", cord, [0.0036] * 9, self.m["pouch_dark"], ["chest"], 10, rows=40, reference=(0, 0, 1))
        for sign in (1, -1):
            spot = self.torso_point(np.array(sign * 0.57), np.array(1.478), 0.018)
            normal = self.normal_at(self.torso_point, sign * 0.57, 1.466)
            turn = np.linspace(0, 2 * np.pi, 14, endpoint=False)
            self.builder.add_plate(f"CapeSeal.{sign}", np.stack([np.cos(turn), np.sin(turn)], 1) * 0.0185, 0.008, spot, normal, (0, 0, 1), self.m["wax" if sign > 0 else "brass"], ["chest"], bevel=0.003)
            self.builder.add_stud(f"CapeSealMark.{sign}", spot + normal * 0.0036, normal, 0.0085, self.m["wax" if sign > 0 else "silver"], ["chest"])

    def strap_path(self, at):
        return -0.72 + 1.75 * at, 1.480 - 0.400 * at**1.05

    def build_bandolier(self):
        at = np.linspace(0, 1, 38)
        angle, height = self.strap_path(at)
        centre = self.torso_point(angle, height, 0.0105)
        along = np.gradient(centre, axis=0)
        along /= np.linalg.norm(along, axis=1)[:, None]
        normals = np.array([self.normal_at(self.torso_point, float(a), float(h)) for a, h in zip(angle, height)])
        across = np.cross(normals, along)
        strip = np.stack([centre + across * wide + normals * out for wide, out in ((-0.0150, -0.005), (-0.0150, 0.002), (0.0150, 0.002), (0.0150, -0.005))], 1)
        self.builder.recalculate(self.builder.add_grid("Bandolier", strip, self.m["strap"], self.torso_bones, wrap=True, cap_start=True, cap_end=True))
        for index, place in enumerate((6, 12, 25, 31)):
            self.add_pouch(f"StrapPouch.{index}", centre[place], normals[place], along[place], (0.021, 0.014, 0.046), "pouch" if index % 2 else "pouch_dark", self.torso_bones)

    def add_pouch(self, name, place, normal, down, size, material, bones):
        wide, deep, tall = size
        normal = unit(normal)
        down = unit(down - normal * (down @ normal))
        middle = place + normal * (deep * 0.92)

        def square(t, angle):
            return 0.22 * deep * np.sin(2 * angle) ** 2

        body = [middle - down * tall * 0.50, middle - down * tall * 0.46, middle + down * tall * 0.10, middle + down * tall * 0.44, middle + down * tall * 0.52]
        self.builder.add_tube(f"{name}.Body", body, [(wide * 0.82, deep * 0.62), (wide * 0.90, deep * 0.76), (wide, deep), (wide * 0.95, deep * 0.88), (wide * 0.70, deep * 0.45)], self.m[material], bones, 24, square, rows=14, reference=tuple(normal))
        lid = [middle - down * tall * 0.56, middle - down * tall * 0.50, middle - down * tall * 0.10, middle - down * tall * 0.02]
        self.builder.add_tube(f"{name}.Flap", lid, [(wide * 0.80, deep * 0.50), (wide * 1.05, deep * 0.98), (wide * 1.09, deep * 1.12), (wide * 1.07, deep * 1.08)], self.m[material], bones, 24, square, rows=10, reference=tuple(normal))
        strap = [(-wide * 0.20, -tall * 0.17), (wide * 0.20, -tall * 0.17), (wide * 0.20, tall * 0.22), (-wide * 0.20, tall * 0.22)]
        front = middle + normal * deep * 1.12
        self.builder.add_plate(f"{name}.Tab", strap, 0.0040, front + down * tall * 0.02, normal, tuple(-down), self.m["strap"], bones)
        self.builder.add_stud(f"{name}.Stud", front + down * tall * 0.10 + normal * 0.002, normal, min(0.0055, wide * 0.17), self.m["brass"], bones)

    def build_pouches(self):
        gear = [(-0.46, 0.030, 0.021, 0.082, "pouch"), (0.50, 0.026, 0.019, 0.070, "pouch_dark"), (-0.98, 0.036, 0.026, 0.104, "pouch_dark"), (-1.62, 0.031, 0.023, 0.084, "pouch"), (2.05, 0.034, 0.024, 0.092, "pouch"), (2.72, 0.040, 0.026, 0.096, "pouch_dark"), (-2.60, 0.034, 0.024, 0.088, "pouch")]
        for index, (angle, wide, deep, tall, material) in enumerate(gear):
            height = 1.000 - tall * 0.42
            spot = self.torso_point(np.array(angle), np.array(1.000), 0.020)
            spot[2] = height
            normal = self.normal_at(self.torso_point, angle, 1.012) * (1, 1, 0)
            self.add_pouch(f"BeltPouch.{index}", spot, normal, np.array([0.0, 0, -1]), (wide, deep, tall), material, self.gear_weights)
        for name, height, radii in (("ThighStrap.0", 0.775, (0.0895, 0.0985)), ("ThighStrap.1", 0.690, (0.0830, 0.0905))):
            x = -float(np.interp(height, [0.53, 0.72, 0.88], [0.115, 0.103, 0.092]))
            self.builder.add_tube(name, [(x, -0.002, height - 0.011), (x, -0.002, height + 0.011)], [radii] * 2, self.m["strap"], ["thigh.R"], 32, rows=4)
        self.add_pouch("ThighPouch", np.array([-0.188, -0.030, 0.735]), np.array([-0.97, -0.25, 0]), np.array([0.05, 0, -1.0]), (0.044, 0.026, 0.128), "pouch", ["thigh.R"])
        for index, (aside, size, rise) in enumerate(((-0.014, 0.0085, 0.052), (0.010, 0.0100, 0.040))):
            base = np.array([-0.213, -0.037 + aside, 0.775])
            self.builder.add_tube(f"PouchScroll.{index}", [base, base + (0.004, 0, 0.030 + rise)], [size] * 2, self.m["paper"], ["thigh.R"], 14, rows=4)

    def gear_weights(self, points):
        x, _, z = points.T
        legs = 0.55 * smoothstep(0.99, 0.88, z)
        side = "L" if x.mean() > 0 else "R"
        return {"hips": 1 - legs, f"thigh.{side}": legs}

    def build_arm(self, side, label):
        bones = [f"upper_arm.{label}", f"forearm.{label}"]
        path = self.arm_path(side)
        joint = np.array([side * (0.19 + self.arm_shift), 0.010, 1.485])
        dome = [joint + np.array([side * lean, 0, rise]) for lean, rise in ((-0.008, 0.016), (-0.006, 0.013), (-0.003, 0.006), (0.0, -0.006))]

        def slashes(t, angle):
            puff = smoothstep(0.02, 0.14, t) * smoothstep(0.50, 0.36, t)
            return 0.0060 * np.sin(angle * 8) * puff + 0.0024 * np.sin(t * 60 + 2.2 * np.sin(angle)) * np.exp(-0.5 * ((t - 0.60) / 0.10) ** 2)

        self.builder.add_tube(f"Sleeve.{label}", np.concatenate([dome, path[1:]]), [(0.0008, 0.0008), (0.020, 0.024), (0.037, 0.041), (0.047, 0.052), (0.056, 0.061), (0.052, 0.056), (0.042, 0.045), (0.040, 0.043), (0.035, 0.038)], self.m["doublet"], bones, 48, slashes, rows=84)
        band = path[2] * 0.30 + path[3] * 0.70
        along = unit(path[3] - path[2])
        self.builder.add_tube(f"SleeveBand.{label}", [band - along * 0.009, band + along * 0.009], [(0.0500, 0.0530)] * 2, self.m["panel"], bones, 32, rows=4)
        end, along = path[5], unit(path[5] - path[4])
        self.builder.add_tube(f"Cuff.{label}", [end - along * 0.085, end - along * 0.080, end - along * 0.010, end - along * 0.004], [(0.0400, 0.0430), (0.0430, 0.0460), (0.0455, 0.0480), (0.0420, 0.0450)], self.m["panel"], [f"forearm.{label}"], 32, rows=12)
        self.builder.add_tube(f"CuffLinen.{label}", [end - along * 0.016, end + along * 0.004, end + along * 0.018], [(0.0380, 0.0410), (0.0400, 0.0430), (0.0440, 0.0470)], self.m["linen"], [f"forearm.{label}"], 48, lambda t, a: 0.0030 * np.sin(a * 11) * t, rows=10)
        for index in range(3):
            spot = end - along * (0.022 + 0.022 * index) + np.array([side * 0.0455, 0.004, 0])
            self.builder.add_stud(f"CuffButton.{label}.{index}", spot, (side, 0, 0.2), 0.0046, self.m["brass"], [f"forearm.{label}"])

    def build_knuckles(self, side, bone, places):
        return

    def build_hand(self, side, label):
        first = len(self.builder.parts)
        super().build_hand(side, label)
        for obj, _ in self.builder.parts[first:]:
            obj.data.materials.append(self.m["body_skin"])
            self.cut_level(obj, 0.846)
            self.cut_level(obj, 0.896)
            for polygon in obj.data.polygons:
                _, y, z = polygon.center
                polygon.material_index = int(z < 0.846 or (y < -0.088 and z < 0.896))

    def cut_level(self, obj, height):
        edit = bmesh.new()
        edit.from_mesh(obj.data)
        bmesh.ops.bisect_plane(edit, geom=[*edit.verts, *edit.edges, *edit.faces], plane_co=(0, 0, height), plane_no=(0, 0, 1), dist=0.0001)
        edit.to_mesh(obj.data)
        edit.free()

    def build_seal_ring(self):
        hook = np.array(SEAL_HOOK)
        outward = unit(SEAL_HOOK * np.array([1, 1, 0]))
        tangent = np.array([-outward[1], outward[0], 0])
        belt = self.torso_point(np.array(1.30), np.array(1.012), 0.016)
        self.builder.add_tube("SealHook", [belt + (0, 0, 0.012), belt + outward * 0.010 + (0, 0, 0.004), hook + (0, 0, -0.006), hook + outward * 0.006 + (0, 0, 0.010)], [0.0036] * 4, self.m["iron"], ["hips"], 10, rows=20, reference=tuple(tangent))
        radius = 0.050
        centre = hook - np.array([0, 0, radius])
        turn = np.linspace(0, 2 * np.pi, 33)
        self.builder.add_tube("SealHoop", centre + radius * (np.cos(turn)[:, None] * np.array([0, 0, 1]) + np.sin(turn)[:, None] * tangent), [0.0038] * 33, self.m["iron"], ["seals"], 12, rows=80, reference=tuple(outward))
        kinds = [("brass", "wood", 0.0150), ("silver", "ebony", 0.0125), ("iron", "iron", 0.0170), ("brass", "brass", 0.0115), ("silver", "wood", 0.0160), ("brass", "ebony", 0.0135), ("iron", "wood", 0.0120), ("silver", "silver", 0.0140)]
        for index, (metal, handle, size) in enumerate(kinds):
            angle = np.pi + (index - 3.5) * 0.36
            root = centre + radius * (np.cos(angle) * np.array([0, 0, 1]) + np.sin(angle) * tangent)
            side = outward * 0.0085 * (-1) ** index
            fall = unit(np.array([0, 0, -1.0]) + tangent * np.sin(angle) * 0.55 + side * 22)
            length = 0.040 + 0.010 * (index % 3)
            loop = root + np.stack([0.0062 * np.cos(turn[::4])[:, None] * fall[None] + 0.0062 * np.sin(turn[::4])[:, None] * outward[None]], 0)[0] + fall * 0.004
            self.builder.add_tube(f"SealLoop.{index}", loop, [0.0014] * len(loop), self.m[metal], ["seals"], 8, rows=24, reference=tuple(tangent))
            top = root + fall * 0.010
            self.builder.add_tube(f"SealHandle.{index}", [top, top + fall * 0.005, top + fall * length * 0.45, top + fall * length * 0.80, top + fall * length], [0.0030, 0.0058, 0.0078, 0.0050, 0.0062], self.m[handle], ["seals"], 14, rows=16, reference=tuple(outward))
            foot = top + fall * length
            self.builder.add_tube(f"SealDie.{index}", [foot - fall * 0.002, foot, foot + fall * 0.006, foot + fall * 0.0075], [size * 0.80, size, size, size * 0.86], self.m[metal], ["seals"], 18, rows=8, reference=tuple(outward))
            if index % 2 == 0:
                self.builder.add_tube(f"SealWax.{index}", [foot + fall * 0.0070, foot + fall * 0.0090], [size * 0.66, size * 0.52], self.m["wax"], ["seals"], 14, rows=3, reference=tuple(outward))

    def build_pocket(self):
        across, rise = np.meshgrid(np.linspace(-1, 1, 13), np.linspace(0, 1, 9))
        gape = 0.0270 * np.sqrt(np.clip(1 - across**4, 0, 1)) * smoothstep(0.0, 0.5, rise)
        points = self.torso_point(0.545 + 0.40 * across + 0.05 * (1 - rise), 1.285 + 0.062 * rise, 0.0040 + gape)
        self.finish_cloth(self.builder.add_grid("BreastPocket", points, self.m["panel"], self.torso_bones), 0.0030)
        self.builder.add_tube("BreastPocketRim", points[-1], [0.0028] * 13, self.m["doublet"], self.torso_bones, 8, rows=30, reference=(0, 0, 1))

    def build_pass(self):
        hold, axis = np.array(PASS_HOLD), unit(PASS_AXIS)
        knuckles = unit(np.array(PASS_KNUCKLES) - axis * (np.array(PASS_KNUCKLES) @ axis))
        normal = np.cross(axis, knuckles)
        normal *= 1 if normal[1] < 0 else -1
        for index, (wide, tall, shift, depth) in enumerate(((0.036, 0.055, 0.000, 0.0030), (0.034, 0.053, 0.004, -0.0012))):
            outline = [(-wide, -tall), (wide, -tall), (wide, tall), (-wide, tall)]
            self.builder.add_plate(f"PassSheet.{index}", outline, 0.0036, hold + axis * (0.033 + shift) + normal * depth, normal, tuple(axis), self.m["paper"], ["pass"], bevel=0.0008)
        self.builder.add_plate("PassRibbon", [(-0.0045, -0.054), (0.0045, -0.054), (0.0045, 0.054), (-0.0045, 0.054)], 0.0020, hold + axis * 0.033 + normal * 0.0058, normal, tuple(axis), self.m["panel"], ["pass"], bevel=0.0004)
        turn = np.linspace(0, 2 * np.pi, 16, endpoint=False)
        blob = np.stack([np.cos(turn), np.sin(turn)], 1) * (0.0130 + 0.0012 * np.sin(turn * 3))[:, None]
        self.builder.add_plate("PassSeal", blob, 0.0050, hold + axis * 0.056 + normal * 0.0070, normal, tuple(axis), self.m["wax"], ["pass"], bevel=0.0018)


class TessalyRuhnBuilder(HumanoidBuilder):
    def __init__(self):
        super().__init__("TessalyRuhn", Path(__file__).resolve().parent)
        self.separate_groups = ("Pass", "Seal")

    def bake_passes(self):
        loose = [self.part("Pass"), self.part("Seal")]
        return [([mesh for mesh in self.meshes if mesh not in loose], loose), (loose, ())]

    def create_materials(self):
        return TessalyMaterials(self.output_dir / "textures")

    def create_skeleton(self):
        skeleton = HumanoidSkeleton(self.name, shoulder_shift=SHOULDER_SHIFT)
        skeleton.forearm_twist = 0.5
        hold = np.array(PASS_HOLD)
        skeleton.add_bone("pass", hold, hold + unit(PASS_AXIS) * 0.08, "chest")
        return skeleton

    def sculpt(self):
        self.followers = [SealRing(self.skeleton)]
        TessalyHead(self.mesh).build()
        outfit = TessalyOutfit(self.mesh)
        self.cape = Cape(outfit.cape_point, self.skeleton)
        self.cape.drag, self.cape.stiffness = 0.90, 25.0
        self.cape.limbs = [limb for limb in self.cape.limbs if "arm" not in limb[0]]
        self.cape.skirt = ((0.0, 0.0, 1.00), (0.0, 0.02, 0.80), 0.150)
        outfit.cape_bones = self.cape.weights
        outfit.build()

    def create_motions(self):
        return deal_motions()


if __name__ == "__main__":
    try:
        TessalyRuhnBuilder().build()
    except Exception:
        traceback.print_exc()
        sys.exit(1)
