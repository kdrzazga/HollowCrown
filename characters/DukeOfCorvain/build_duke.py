import sys
import traceback
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from AldrenVey.build_aldren import AldrenOutfit
from common.modelling.cape import Cape
from common.modelling.character import SwordsmanBuilder
from common.modelling.courtplay import Salute
from common.modelling.head import CHIN_HEIGHT, EYE_X, EYE_Z, VariedHead
from common.modelling.outfit import Outfit
from common.modelling.sculpting import MaterialLibrary, bump, fractal_noise, monotone_curve, smoothstep, superellipse, value_noise
from common.modelling.wardenplay import WardenDraw, WardenStance, warden_moves
from DukeOfCorvain.rapier import Rapier


class DukeMaterials(MaterialLibrary):
    def define(self):
        return super().define() | {
            "gold": self.make("CourtGold", (0.640, 0.400, 0.120), 0.28, metallic=0.95),
            "garnet": self.make("Garnet", (0.220, 0.008, 0.014), 0.12),
            "brocade": self.make("IvoryBrocade", (0.6, 0.55, 0.45), 0.62, normal=self.cloth_normal, colour_map=self.make_brocade()),
            "cape": self.make_cloth("CrimsonVelvet", (0.370, 0.040, 0.050), 17),
            "lining": self.make("GoldSatin", (0.430, 0.270, 0.085), 0.42, normal=self.cloth_normal),
            "ermine": self.make("Ermine", (0.8, 0.78, 0.74), 0.95, colour_map=self.make_ermine()),
            "ruff": self.make("RuffLinen", (0.800, 0.780, 0.730), 0.85),
            "trousers": self.make_cloth("CrimsonHose", (0.235, 0.035, 0.040), 23),
            "boots": self.make("CourtBoots", (0.055, 0.026, 0.016), 0.30, normal=self.leather_normal),
            "gloves": self.make("IvoryKid", (0.560, 0.500, 0.400), 0.55, normal=self.leather_normal),
            "scabbard": self.make("CrimsonScabbard", (0.150, 0.012, 0.018), 0.40, normal=self.leather_normal),
        }

    def make_brocade(self):
        size = 512
        ys, xs = np.mgrid[0:size, 0:size] / size
        thread = np.zeros((size, size))
        for shift in (0.0, 0.5):
            x, y = (xs + shift) % 1 - 0.5, (ys + shift) % 1 - 0.5
            radius, angle = np.hypot(x * 1.25, y), np.arctan2(y, x * 1.25)
            petals = 0.125 + 0.050 * np.cos(angle * 6)
            thread = np.maximum(thread, smoothstep(0.010, 0.0, np.abs(radius - petals) - 0.012))
            thread = np.maximum(thread, smoothstep(0.045, 0.030, radius))
            ogee = np.abs(np.abs(x) - 0.25 - 0.11 * np.cos(y * 2 * np.pi))
            thread = np.maximum(thread, smoothstep(0.016, 0.006, ogee))
        weave = 0.94 + 0.06 * np.sin(xs * 2 * np.pi * 64) * np.sin(ys * 2 * np.pi * 64)
        ground, gold = np.array([0.790, 0.730, 0.610]), np.array([0.620, 0.440, 0.180])
        colour = (ground + (gold - ground) * 0.80 * thread[..., None]) * weave[..., None]
        return self.save_image("brocade_colour", colour)

    def make_ermine(self):
        size = 512
        ys, xs = np.mgrid[0:size, 0:size] / size
        colour = np.broadcast_to(np.array([0.860, 0.840, 0.790]), (size, size, 3)) * (1 + 0.07 * value_noise(xs * 90, ys * 26, 5))[..., None]
        tails = np.zeros((size, size))
        for shift in (0.0, 0.5):
            x, y = (xs * 2 + shift) % 1 - 0.5, (ys * 2 + shift) % 1 - 0.5
            width = 0.050 * smoothstep(-0.16, 0.10, y) + 0.008
            tails = np.maximum(tails, smoothstep(1.3, 0.7, np.abs(x) / width) * smoothstep(0.17, 0.13, np.abs(y)))
        return self.save_image("ermine_colour", colour * (1 - 0.95 * tails[..., None]))


class DukeHead(VariedHead):
    def __init__(self, builder):
        super().__init__(builder, "")
        self.texture_size = 2048
        self.skin_tone = np.array([0.745, 0.575, 0.490])
        self.ear_tone = np.array([0.68, 0.47, 0.40])
        self.hair_dark, self.hair_range = np.array([0.400, 0.390, 0.385]), np.array([0.330, 0.325, 0.315])
        self.scalp_tone, self.brow_tone, self.beard_tone = (0.560, 0.500, 0.460), (0.330, 0.300, 0.285), (0.60, 0.52, 0.47)
        self.stubble = (0.0, 0.0)
        self.hair_volume = 1.45
        self.iris_tone = np.array([0.30, 0.35, 0.38])
        self.neck_size = (0.0500, 0.042, 0.066)
        self.size = np.array([0.945, 1.000, 1.030])
        self.jowls = -0.045
        self.eye_size, self.eye_gap = 0.94, -0.0012
        self.nose_width, self.nose_out, self.nose_drop = -0.10, 0.0070, 0.0040
        self.mouth_width, self.mouth_drop = -0.02, 0.0016
        self.brow_drop = -0.0016
        self.beard_length, self.moustache_length = 0.0120, 0.0075
        self.budgets |= {"Head": 13000, "Hair": 5200, "Beard": 2600, "Moustache": 1600, "Ear": 700, "Eye": 600}

    def hairline(self, azimuth):
        angles = [0, 8, 18, 30, 42, 54, 64, 74, 86, 93, 99, 112, 125, 150, 180]
        heights = [0.1930, 0.1945, 0.2060, 0.2080, 0.1960, 0.1700, 0.1400, 0.1060, 0.0820, 0.0980, 0.1180, 0.1080, 0.0640, 0.0160, 0.0080]
        return monotone_curve(angles, heights, np.degrees(np.abs(azimuth)))

    def relief(self, x, z):
        ax = np.abs(x)
        out = super().relief(x, z)
        out += 0.0046 * bump(ax, z - 0.1060, 0.0075, 0.0100)
        out += 0.0030 * bump(ax - 0.0480, z - 0.0960, 0.0120, 0.0075)
        out -= 0.0050 * bump(ax - 0.0470, z - 0.0660, 0.0120, 0.0150)
        out -= 0.0018 * np.exp(-0.5 * ((ax - 0.0185 - (0.078 - z) * 0.52) / 0.0026) ** 2) * smoothstep(0.044, 0.054, z) * smoothstep(0.084, 0.074, z)
        for height in (0.1560, 0.1655, 0.1750):
            out -= 0.0010 * np.exp(-0.5 * ((z - height - 0.0018 * np.cos(ax * 70)) / 0.0011) ** 2) * smoothstep(0.046, 0.026, ax)
        out -= 0.0016 * np.exp(-0.5 * ((z - 0.1035 - 0.10 * np.abs(ax - EYE_X)) / 0.0014) ** 2) * smoothstep(0.020, 0.010, np.abs(ax - EYE_X))
        return out

    def paint_marks(self, tint, x, azimuth, z, front, scalp):
        ax = np.abs(x)
        tint(front * 0.26 * bump(ax - 0.030, z - 0.1040, 0.014, 0.0060), (0.440, 0.300, 0.300))
        for height in (0.1560, 0.1655, 0.1750):
            tint(front * 0.28 * np.exp(-0.5 * ((z - height - 0.0018 * np.cos(ax * 70)) / 0.0010) ** 2) * smoothstep(0.046, 0.026, ax), (0.500, 0.330, 0.280))
        for spread in (-0.0050, 0.0, 0.0050):
            tint(front * 0.28 * np.exp(-0.5 * ((z - 0.1175 - spread - (ax - 0.050) * spread * 70) / 0.0007) ** 2) * smoothstep(0.0490, 0.0520, ax) * smoothstep(0.0640, 0.0580, ax), (0.480, 0.320, 0.280))
        for place, height, size in ((0.050, 0.152, 0.0026), (-0.041, 0.171, 0.0021), (0.057, 0.141, 0.0017)):
            tint(front * 0.30 * bump(x - place, z - height, size, size * 0.8), (0.440, 0.290, 0.230))

    def beard_cover(self, azimuth, ax, z):
        goatee = smoothstep(1.15, 0.75, np.hypot(ax / (0.0215 + 0.06 * np.clip(z - 0.02, 0, 0.03)), (z - 0.0140) / 0.0285))
        mouth = smoothstep(1.25, 0.95, np.hypot(ax / 0.024, (z - 0.0475) / 0.0110))
        return goatee * (1 - mouth) * smoothstep(1.2, 0.9, np.abs(azimuth))

    def build(self):
        super().build()
        self.build_beard_point()
        self.build_moustache_tips()
        self.build_masks()

    def hair_ripple(self, t, angle):
        return 0.0011 * np.sin(angle * 9 + t * 7)

    def build_beard_point(self):
        chin = np.array([0.0, -0.0790, CHIN_HEIGHT + 0.0130])
        path = [chin + (0, 0.004, 0.014), chin, chin + (0, -0.003, -0.020), chin + (0, -0.009, -0.043), chin + (0, -0.017, -0.058)]
        self.builder.add_tube("BeardPoint", path, [(0.0150, 0.0110), (0.0190, 0.0130), (0.0140, 0.0115), (0.0075, 0.0070), (0.0010, 0.0010)], self.hair, ["head"], 30, self.hair_ripple, rows=34, reference=(1, 0, 0))

    def build_moustache_tips(self):
        for side in (1, -1):
            places = ((0.0200, 0.0590, 0.0050), (0.0300, 0.0535, 0.0060), (0.0400, 0.0530, 0.0060), (0.0475, 0.0600, 0.0070), (0.0490, 0.0670, 0.0080))
            path = [self.lifted(np.array([self.angle_at(side * x, z)]), np.array([z]), lift)[0] for x, z, lift in places]
            self.builder.add_tube(f"MoustacheTip.{side}", path, [0.0030, 0.0042, 0.0032, 0.0018, 0.0006], self.hair, ["head"], 12, rows=30)

    def lifted(self, theta, z, lift):
        x, forward = self.surface(theta, z)
        scale = 1 + lift / np.maximum(np.hypot(x, forward), 0.02)
        return self.to_world(x * scale, forward * scale, z)

    def mask_edges(self, turn):
        low = monotone_curve([0, 9, 18, 34, 56, 74], [0.0760, 0.0775, 0.0930, 0.0960, 0.1060, 0.1220], turn)
        high = monotone_curve([0, 12, 30, 52, 74], [0.1470, 0.1500, 0.1530, 0.1620, 0.1390], turn)
        return low, high

    def mask_surface(self, across, rise, lift):
        low, high = self.mask_edges(np.abs(across) * 74)
        return self.lifted(np.radians(across * 74), low + (high - low) * rise, lift)

    def build_masks(self):
        self.build_mask("FaceMask", lambda points: points, np.array([0.0, -1.0, 0.0]), ["head"])
        turn, rise = np.meshgrid(np.linspace(72, 288, 80), np.linspace(-1, 1, 4))
        lift = 0.0085 * np.sin(np.radians((turn - 72) / 216 * 180)).clip(0) ** 0.35 + 0.004
        ribbon = self.lifted(np.radians(np.where(turn > 180, turn - 360, turn)), 0.1300 + 0.0055 * rise, lift)
        strap = self.builder.add_grid("FaceMaskRibbon", ribbon, self.builder.materials["cape"], ["head"])
        self.builder.apply_modifier(strap, "SOLIDIFY", thickness=0.0016, offset=0)
        outward = np.array([-0.760, -0.650, 0.060])
        outward /= np.linalg.norm(outward)
        self.build_mask("BeltMask", lambda points: self.hang_at_belt(points, outward), outward, self.belt_mask_weights)

    def belt_mask_weights(self, points):
        return {"hips": np.full(len(points), 0.45), "thigh.R": np.full(len(points), 0.55)}

    def hang_at_belt(self, points, outward):
        across = np.cross((0, 0, 1.0), outward)
        across /= np.linalg.norm(across)
        up = np.cross(outward, across)
        local = points - np.array([0.0, -0.0960, CHIN_HEIGHT + 0.1220])
        tilt = np.radians(-14)
        side = local[..., 0] * np.cos(tilt) - local[..., 2] * np.sin(tilt)
        height = local[..., 0] * np.sin(tilt) + local[..., 2] * np.cos(tilt)
        spot = np.array([-0.1480, -0.1180, 0.9250])
        return spot + side[..., None] * across + height[..., None] * up - 0.42 * local[..., 1, None] * outward

    def build_mask(self, name, place, outward, bones):
        gold, crimson = self.builder.materials["gold"], self.builder.materials["cape"]
        across, rise = np.meshgrid(np.linspace(-1, 1, 161), np.linspace(0, 1, 61))
        points = self.mask_surface(across, rise, 0.0060)
        aside, height = np.abs(points[..., 0]) - 0.0310, points[..., 2] - CHIN_HEIGHT - EYE_Z * self.size[2]
        hole = np.hypot(aside / 0.0182, (height - aside * 0.22) / 0.0098)
        points = self.mask_surface(across, rise, 0.0060 + 0.0016 * np.exp(-0.5 * ((hole - 1.75) / 0.14) ** 2))
        plate = self.builder.add_grid(name, place(points), gold, bones)
        self.builder.keep_vertices(plate, (hole > 1.0).ravel())
        self.builder.recalculate(plate)
        self.orient(plate, outward)
        self.builder.simplify(plate, 5000)
        self.builder.apply_modifier(plate, "SOLIDIFY", thickness=0.0022, offset=-1)
        outline = np.concatenate([points[0, ::2], points[::2, -1], points[-1, ::-2], points[::-2, 0]])
        self.builder.add_tube(f"{name}Edge", place(outline), [0.0022] * len(outline), crimson, bones, 8, rows=230, reference=(0.3, 1, 0.1))
        angles = np.linspace(0, 2 * np.pi, 33)
        for side in (1, -1):
            x = side * (0.0310 + 0.0186 * np.cos(angles))
            z = EYE_Z + (0.0102 * np.sin(angles) + 0.22 * 0.0186 * np.cos(angles)) / self.size[2]
            theta = np.array([self.angle_at(a, b) for a, b in zip(x, z)])
            rim = place(self.lifted(theta, z, 0.0066))
            self.builder.add_tube(f"{name}Eye.{side}", rim, [0.0017] * len(rim), gold, bones, 8, rows=70, reference=(0.3, 1, 0.1))
        for angle, level in ((0, 0.1400), (26, 0.1445), (-26, 0.1445), (46, 0.1480), (-46, 0.1480)):
            inner, spot = (place(self.lifted(np.array([np.radians(angle)]), np.array([level]), lift))[0] for lift in (0.0, 0.0072))
            self.builder.add_stud(f"{name}Gem.{angle}", spot, spot - inner, 0.0040, self.builder.materials["garnet"], bones)

    def angle_at(self, x, z):
        theta = np.linspace(-1.5, 1.5, 300)
        return float(np.interp(x, self.lifted(theta, np.full(300, z), 0.0)[:, 0], theta))


class Gilded:
    def __init__(self, library):
        self.library = library

    def __getitem__(self, key):
        return self.library["gold" if key == "steel" else key]


class DukeOutfit(AldrenOutfit):
    def __init__(self, builder, weapon):
        super().__init__(builder, weapon)
        self.m = Gilded(builder.materials)
        self.hand_material = "gloves"
        self.leg_bulk = 0.92
        self.cape_heights = [1.545, 1.532, 1.508, 1.478, 1.430, 1.370, 1.250, 1.080, 0.860, 0.500, 0.130]

    def torso_shape(self, theta, z, inflate=0.0):
        keys = [0.90, 0.98, 1.06, 1.14, 1.22, 1.32, 1.40, 1.46, 1.505, 1.535, 1.560]
        width = monotone_curve(keys, [0.160, 0.160, 0.152, 0.148, 0.152, 0.164, 0.172, 0.168, 0.140, 0.090, 0.062], z) + inflate
        front = monotone_curve(keys, [0.104, 0.116, 0.128, 0.132, 0.128, 0.124, 0.118, 0.104, 0.082, 0.060, 0.048], z) + inflate
        back = monotone_curve(keys, [0.112, 0.116, 0.104, 0.098, 0.102, 0.114, 0.122, 0.120, 0.106, 0.088, 0.072], z) + inflate
        return superellipse(theta, width, front, back, 2.2)

    def torso_point(self, theta, z, lift=0.0):
        x, forward = self.torso_shape(theta, z, 0.004 + lift)
        facing = smoothstep(0.1, 0.5, np.cos(theta))
        relief = 0.0045 * np.exp(-0.5 * (x / 0.016) ** 2)
        relief = relief - 0.0030 * sum(np.exp(-0.5 * ((np.abs(x) - place) / 0.0030) ** 2) for place in (0.046, 0.088))
        return np.stack([x, -(forward + relief * facing), np.broadcast_to(z, x.shape)], -1)

    def build(self):
        self.build_torso()
        self.build_belts()
        self.build_skirt()
        self.build_cape()
        self.build_mantle()
        self.build_ruff()
        self.build_chain()
        for side, label in ((1, "L"), (-1, "R")):
            self.build_arm(side, label)
            Outfit.build_hand(self, side, label)
            self.build_rings(side, label)
            self.build_leg(side, label)
        self.build_hangers()

    def braid(self, t, angle):
        return 0.0008 * np.sin(t * 360 + angle)

    def build_torso(self):
        theta, z = np.meshgrid(np.linspace(-np.pi, np.pi, 113), np.linspace(0.985, 1.560, 70))
        obj = self.builder.add_grid("Doublet", self.torso_point(theta, z), self.m["brocade"], self.torso_bones, np.stack([theta / np.pi * 5, z * 9], -1))
        self.builder.weld(obj)
        self.builder.recalculate(obj)
        heights = np.linspace(1.030, 1.490, 30)
        for sign in (-1, 1):
            path = self.torso_point(np.array([self.angle_for(sign * 0.018, height) for height in heights]), heights, 0.0030)
            self.builder.add_tube(f"DoubletBraid.{sign}", path, [0.0034] * 30, self.m["gold"], self.torso_bones, 8, self.braid, rows=260, reference=(1, 0, 0))
        for index, height in enumerate(np.linspace(1.065, 1.470, 13)):
            spot = self.torso_point(np.array(0.0), np.array(float(height)), 0.0030)
            self.builder.add_stud(f"DoubletButton.{index}", spot, self.normal_at(self.torso_point, 0.0, float(height)), 0.0072, self.m["gold"], self.torso_bones)

    def angle_for(self, x, height):
        theta = np.linspace(-1.2, 1.2, 121)
        return float(np.interp(x, self.torso_point(theta, np.full(121, height))[:, 0], theta))

    def build_belts(self):
        self.add_belt("Belt", 1.010, 0.019, 0.009)
        self.add_buckle("0", 0.0, 1.010, 0.009, 0.029)
        for index, angle in enumerate(np.linspace(-np.pi, np.pi, 28, endpoint=False)):
            if abs(angle) > 0.35:
                spot = self.torso_point(np.array(angle), np.array(1.010), 0.013)
                self.builder.add_stud(f"BeltStud.{index}", spot, self.normal_at(self.torso_point, angle, 1.010), 0.0052, self.m["gold"], self.torso_bones)

    def skirt_point(self, theta, drop):
        spread = drop**0.8
        x, forward = superellipse(theta, 0.168 + 0.064 * spread, 0.118 + 0.050 * spread, 0.124 + 0.052 * spread, 2.3)
        pleats = 1 + 0.034 * drop * np.sin(theta * 16 + 0.4 * np.sin(theta * 3))
        return np.stack([x * pleats, -forward * pleats, 1.015 - 0.330 * drop], -1)

    def build_skirt(self):
        gap = 0.115
        theta, drop = np.meshgrid(np.linspace(gap, 2 * np.pi - gap, 129), np.linspace(0, 1, 24))
        theta = theta + 0.10 * drop * (np.pi - theta) / np.pi
        points = self.skirt_point(theta, drop)
        obj = self.builder.add_grid("DoubletSkirt", points, self.m["brocade"], self.skirt_weights, np.stack([theta / np.pi * 5, points[..., 2] * 9], -1))
        self.finish_cloth(obj, 0.0045)
        edge = np.concatenate([points[:, 0], points[-1, 1:-1], points[::-1, -1]])
        self.builder.add_tube("SkirtHem", edge, [0.0052] * len(edge), self.m["gold"], self.skirt_weights, 8, self.braid, rows=420, reference=(0.03, 0.02, 1))

    def build_cape(self):
        along = np.r_[np.linspace(0, 0.22, 20, endpoint=False), np.linspace(0.22, 1, 46)]
        grid_around, grid_along = np.meshgrid(np.linspace(-1, 1, 113), along)
        points = self.cape_point(grid_along, grid_around)
        obj = self.builder.add_grid("Cape", points, self.m["cape"], self.cape_bones)
        self.face_outward(obj)
        obj.data.materials.append(self.m["lining"])
        self.builder.apply_modifier(obj, "SOLIDIFY", thickness=0.005, offset=-1, material_offset=1)
        for name, edge, reference in (("R", points[18::2, 0], (0, 1, 0)), ("L", points[18::2, -1], (0, 1, 0)), ("Hem", points[-1, ::2], (0, 0, 1))):
            self.builder.add_tube(f"CapeFur{name}", edge, [(0.0150, 0.0125)] * len(edge), self.m["ermine"], self.cape_bones, 14, self.fur, rows=150, reference=reference)

    def fur(self, t, angle):
        return 0.0035 * fractal_noise(t * 90 + np.cos(angle) * 2, np.sin(angle) * 3 + t * 40, 3, 9)

    def build_mantle(self):
        around, along = np.meshgrid(np.linspace(-1, 1, 129), np.linspace(0.015, 0.205, 34))
        points = self.cape_point(along, around)
        step = 0.004
        sideways = self.cape_point(along, around + step) - self.cape_point(along, around - step)
        downwards = self.cape_point(along + step, around) - self.cape_point(along - step, around)
        normal = np.cross(sideways, downwards)
        normal /= np.linalg.norm(normal, axis=-1, keepdims=True)
        if (normal * (points * (1, 1, 0))).sum() < 0:
            normal = -normal
        edge = np.minimum((along - 0.015) / 0.030, (0.205 - along) / 0.022)
        edge = np.sqrt(np.clip(np.minimum(edge, (1 - np.abs(around)) / 0.025), 0, 1))
        tufts = 0.0028 * fractal_noise(around * 46, along * 170, 3, 13)
        points = points + normal * ((0.0150 + tufts) * edge - 0.001)[..., None]
        points[..., 2] -= 0.006 * edge
        obj = self.builder.add_grid("Mantle", points, self.m["ermine"], self.cape_bones, np.stack([around * 5, along * 12], -1))
        self.face_outward(obj)

    def build_ruff(self):
        theta, reach = np.meshgrid(np.linspace(-np.pi, np.pi, 420, endpoint=False), np.linspace(0, 1, 7))
        out = 0.060 * reach
        x, forward = superellipse(theta, 0.060 + out, 0.056 + out, 0.078 + out * 0.85, 2.0)
        behind, ahead = smoothstep(0.2, -1.0, np.cos(theta)), smoothstep(0.0, 1.0, np.cos(theta))
        z = 1.5700 + reach * (0.0150 * np.sin(theta * 26) + 0.018 * behind - 0.010 * ahead)
        points = np.stack([x, -(forward - 0.006), z], -1)
        obj = self.builder.add_grid("Ruff", points, self.m["ruff"], ["chest", "neck"], wrap=True)
        self.builder.apply_modifier(obj, "SOLIDIFY", thickness=0.0014, offset=0)
        turn, rise = np.meshgrid(np.linspace(-np.pi, np.pi, 64, endpoint=False), np.linspace(0, 1, 12))
        x, forward = superellipse(turn, 0.0640 - 0.004 * rise, 0.0580 - 0.004 * rise, 0.0820 - 0.004 * rise, 2.0)
        band = np.stack([x, -(forward - 0.010 * (1 - rise)), 1.528 + rise * 0.056], -1)
        self.builder.recalculate(self.builder.add_grid("RuffBand", band, self.m["ruff"], ["chest", "neck"], wrap=True))

    def build_chain(self):
        angles = np.linspace(-0.86, 0.86, 25)
        heights = 1.350 + 0.125 * (np.abs(angles) / 0.86) ** 1.35
        path = self.torso_point(angles, heights, 0.0120)

        def links(t, angle):
            return 0.0014 * np.sin(t * 2 * np.pi * 46 + 2 * angle)

        self.builder.add_tube("CollarOfOffice", path, [0.0036] * 25, self.m["gold"], ["chest"], 8, links, rows=280, reference=(0, 0, 1))
        corners = np.radians(np.arange(8) * 45 + 22.5)
        octagon = np.stack([np.cos(corners), np.sin(corners)], 1)
        for index in range(0, 25, 4):
            if index != 12:
                normal = self.normal_at(self.torso_point, float(angles[index]), float(heights[index]))
                self.builder.add_plate(f"CollarLink.{index}", octagon * 0.0150, 0.0060, path[index], normal, (0, 0, 1), self.m["gold"], ["chest"], bevel=0.002)
                self.builder.add_stud(f"CollarGem.{index}", path[index] + normal * 0.003, normal, 0.0075, self.m["garnet"], ["chest"])
        spot = self.torso_point(np.array(0.0), np.array(1.320), 0.0130)
        normal = self.normal_at(self.torso_point, 0.0, 1.320)
        points = np.arange(16)
        star = np.stack([np.cos(points * np.pi / 8), np.sin(points * np.pi / 8)], 1) * np.where(points % 2, 0.019, 0.034)[:, None]
        self.builder.add_plate("Medallion", star, 0.0060, spot, normal, (0, 0, 1), self.m["gold"], ["chest"], bevel=0.002)
        self.builder.add_stud("MedallionGem", spot + normal * 0.003, normal, 0.0125, self.m["garnet"], ["chest"])

    def build_arm(self, side, label):
        bones = self.arm_sets[label]
        radii = [(0.060, 0.066), (0.078, 0.084), (0.077, 0.083), (0.050, 0.054), (0.045, 0.049), (0.040, 0.043)]

        def slashes(t, angle):
            puff = smoothstep(0.02, 0.14, t) * smoothstep(0.47, 0.33, t)
            return 0.0075 * puff * np.cos(angle * 9) + 0.0016 * np.sin(t * 58 + 2.2 * np.sin(angle)) * np.exp(-0.5 * ((t - 0.58) / 0.09) ** 2)

        path = self.arm_path(side)
        self.builder.add_tube(f"Sleeve.{label}", path, radii, self.m["brocade"], bones, 90, slashes, rows=80)
        band, reach = path[2] + (path[3] - path[2]) * 0.62, (path[3] - path[2]) * 0.085
        self.builder.add_tube(f"SleeveBand.{label}", [band - reach, band + reach], [(0.0610, 0.0650), (0.0580, 0.0620)], self.m["cape"], bones, 36, rows=4)
        cuff = np.array([(side * 0.318, -0.011, 1.035), (side * 0.327, -0.020, 1.000), (side * 0.334, -0.028, 0.965)])
        self.builder.add_tube(f"Cuff.{label}", cuff[:2], [(0.0500, 0.0530), (0.0530, 0.0560)], self.m["cape"], bones, 36, rows=6)
        self.builder.add_tube(f"CuffBraid.{label}", [cuff[1] - (0, 0, 0.003), cuff[1] + (0, 0, 0.003)], [(0.0550, 0.0580)] * 2, self.m["gold"], bones, 36, rows=3)

        def lace(t, angle):
            return 0.0050 * t * np.sin(angle * 11)

        self.builder.add_tube(f"CuffLace.{label}", cuff[1:], [(0.0440, 0.0470), (0.0510, 0.0560)], self.m["ruff"], bones, 110, lace, rows=10)

    def build_knuckles(self, side, bone, places):
        return

    def build_rings(self, side, label):
        finger = -0.055 if side > 0 else -0.032
        centre = np.array([side * 0.3455, finger - 0.003, 0.852])
        self.builder.add_tube(f"SignetRing.{label}", [centre - (0, 0, 0.0035), centre + (0, 0, 0.0035)], [0.0128] * 2, self.m["gold"], [f"fingers.{label}"], 20, rows=3)
        self.builder.add_stud(f"SignetGem.{label}", centre + (side * 0.0125, 0, 0), (side, 0, 0), 0.0070, self.m["garnet"], [f"fingers.{label}"])

    def build_boot_straps(self, side, label, boot_bones):
        x, y = side * 0.1165, -0.001
        self.builder.add_tube(f"BootCuff.{label}", [(x, y, 0.448), (x, y, 0.480), (x, y, 0.512)], [(0.0715, 0.0775), (0.0745, 0.0805), (0.0790, 0.0850)], self.m["cape"], boot_bones, 36, rows=10)
        for height, size in ((0.448, 0.0725), (0.512, 0.0800)):
            self.builder.add_tube(f"BootBraid.{label}.{height}", [(x, y, height - 0.003), (x, y, height + 0.003)], [(size, size + 0.006)] * 2, self.m["gold"], boot_bones, 36, rows=3)


class DukeOfCorvainBuilder(SwordsmanBuilder):
    def __init__(self):
        super().__init__("DukeOfCorvain", Path(__file__).resolve().parent)
        self.separate_groups = ("Scabbard", "FaceMask", "BeltMask")

    def create_materials(self):
        return DukeMaterials(self.output_dir / "textures")

    def create_skeleton(self):
        skeleton = super().create_skeleton()
        skeleton.forearm_twist = 0.5
        return skeleton

    def create_weapon(self):
        return Rapier(mouth=(0.222, -0.100, 1.040), direction=(0.080, 0.600, -0.796), flat_hint=(1, 0, 0))

    def create_draw(self):
        return WardenDraw(self.weapon.blade_length, self.girth)

    def create_stance(self):
        return WardenStance()

    def create_fight_moves(self):
        return [*warden_moves(), Salute()]

    def bake_passes(self):
        worn, hung = self.part("FaceMask"), self.part("BeltMask")
        body = [mesh for mesh in self.meshes if mesh not in (worn, hung)]
        return [(body, [worn, hung]), ([worn, hung], [])]

    def sculpt(self):
        DukeHead(self.mesh).build()
        outfit = DukeOutfit(self.mesh, self.weapon)
        self.cape = Cape(outfit.cape_point, self.skeleton, outfit.sheath_contact)
        outfit.cape_bones = self.cape.weights
        outfit.build()


if __name__ == "__main__":
    try:
        DukeOfCorvainBuilder().build()
    except Exception:
        traceback.print_exc()
        sys.exit(1)
