import sys
import traceback
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from common.modelling.character import HumanoidBuilder
from common.modelling.envoyplay import envoy_motions
from common.modelling.head import CHIN_HEIGHT
from common.modelling.robes import RobedOutfit
from common.modelling.sculpting import MaterialLibrary, bump, monotone_curve, smoothstep, superellipse, value_noise
from common.modelling.skeleton import HumanoidSkeleton
from Townswoman.build_townswoman import TownswomanHead, TownswomanOutfit

ENVOY_SKIN = np.array([0.690, 0.520, 0.420])


class EnvoyMaterials(MaterialLibrary):
    def define(self):
        return super().define() | {
            "steel": self.make("OldGold", (0.610, 0.390, 0.130), 0.28, metallic=0.95),
            "gold_leaf": self.make("GoldLeafSkin", (0.700, 0.450, 0.150), 0.24, metallic=0.95),
            "strap": self.make("GiltLeather", (0.110, 0.066, 0.030), 0.45, normal=self.leather_normal),
            "dyed": self.make("CoinDamask", (0.05, 0.09, 0.07), 0.60, normal=self.cloth_normal, colour_map=self.make_coin_damask()),
            "second": self.make("OldGoldBraid", (0.540, 0.350, 0.120), 0.36, metallic=0.85),
            "lining": self.make_cloth("EmberSilk", (0.400, 0.170, 0.075), 17),
            "linen": self.make_cloth("BlackSilk", (0.060, 0.056, 0.058), 7),
            "trousers": self.make_cloth("EnvoyStockings", (0.090, 0.080, 0.080), 23),
            "boots": self.make("EnvoyShoes", (0.045, 0.030, 0.022), 0.32, normal=self.leather_normal),
            "body_skin": self.make("BodySkin", (0.4, 0.25, 0.18), 0.56, colour_map=self.make_cloth_colour("body_skin_colour", ENVOY_SKIN, 0.05, 3)),
            "pages": self.make("LedgerPages", (0.640, 0.560, 0.410), 0.85),
        }

    def make_coin_damask(self):
        size = 512
        ys, xs = np.mgrid[0:size, 0:size] / size
        thread = np.zeros((size, size))
        for shift in (0.0, 0.5):
            x, y = (xs + shift) % 1 - 0.5, (ys + shift) % 1 - 0.5
            radius, angle = np.hypot(x, y), np.arctan2(y, x)
            ring = smoothstep(0.020, 0.010, np.abs(radius - 0.200))
            star = smoothstep(0.012, 0.0, radius - 0.085 - 0.045 * np.cos(angle * 4))
            thread = np.maximum(thread, np.maximum(ring, star))
        weave = 0.92 + 0.08 * np.sin(xs * 2 * np.pi * 64) * np.sin(ys * 2 * np.pi * 64)
        ground, gold = np.array([0.105, 0.165, 0.135]), np.array([0.430, 0.330, 0.150])
        return self.save_image("coin_damask_colour", (ground + (gold - ground) * 0.75 * thread[..., None]) * weave[..., None])


class EnvoyHead(TownswomanHead):
    def __init__(self, builder):
        super().__init__(builder, "")
        self.texture_size = 2048
        self.skin_tone = ENVOY_SKIN * 1.02
        self.ear_tone = ENVOY_SKIN * np.array([0.94, 0.86, 0.84])
        self.beard_tone = tuple(self.skin_tone)
        self.hair_dark, self.hair_range = np.array([0.070, 0.055, 0.050]), np.array([0.100, 0.085, 0.078])
        self.scalp_tone, self.brow_tone = (0.120, 0.090, 0.078), (0.095, 0.070, 0.060)
        self.iris_tone = np.array([0.30, 0.19, 0.06])
        self.size = np.array([0.930, 0.955, 0.975])
        self.jowls = -0.130
        self.eye_size, self.eye_gap = 1.08, 0.0012
        self.nose_width, self.nose_out, self.nose_drop = -0.12, 0.0010, 0.0005
        self.mouth_width = 0.05
        self.brow_drop = -0.0030
        self.blush = 0.10
        self.lip_colour, self.lip_strength = (0.560, 0.170, 0.150), 0.75
        self.budgets |= {"Head": 13000, "Hair": 4200, "Ear": 600, "Eye": 500}

    def relief(self, x, z):
        ax = np.abs(x)
        out = super().relief(x, z) + 0.0030 * bump(ax - 0.0480, z - 0.0960, 0.0120, 0.0080)
        return out - 0.0012 * np.exp(-0.5 * ((ax - 0.0185 - (0.078 - z) * 0.50) / 0.0026) ** 2) * smoothstep(0.044, 0.054, z) * smoothstep(0.084, 0.074, z)

    def paint_marks(self, tint, x, azimuth, z, front, scalp):
        super().paint_marks(tint, x, azimuth, z, front, scalp)
        ax = np.abs(x)
        tint(front * 0.45 * bump(ax - 0.0318, z - 0.1285, 0.0150, 0.0034), (0.450, 0.290, 0.110))
        streak = np.exp(-0.5 * ((x - 0.026) / 0.004) ** 2) * smoothstep(0.17, 0.18, z)
        tint(streak * scalp * 0.5, (0.600, 0.570, 0.540))

    def build_updo(self):
        self.build_crown_braid()
        self.build_bun(np.array([0.0, 0.100, CHIN_HEIGHT + 0.150]), 1.25)
        gold = self.builder.materials["steel"]
        for side in (1, -1):
            lobe = self.to_world(np.array([side * 0.0800]), np.array([-0.0060]), np.array([0.0760]))[0]
            self.builder.add_tube(f"EarringWire.{side}", [lobe, lobe - (0, 0, 0.012)], [0.0012] * 2, gold, ["head"], 8, rows=4)
            self.builder.add_tube(f"EarringDrop.{side}", [lobe - (0, 0, drop) for drop in (0.011, 0.018, 0.028, 0.034)], [0.0010, 0.0042, 0.0062, 0.0010], gold, ["head"], 12, rows=14)
        across = np.linspace(-1.30, 1.30, 41)
        height = 0.1830 - 0.0160 * np.abs(across) ** 1.5
        x, forward = self.surface(across, height)
        grow = 1 + (0.0105 - 0.0130 * smoothstep(1.12, 1.28, np.abs(across))) / np.hypot(x, forward)
        self.builder.add_tube("BrowChain", self.to_world(x * grow, forward * grow, height), [0.0021] * 41, gold, ["head"], 8, lambda t, a: 0.0008 * np.sin(t * 2 * np.pi * 50 + 2 * a), rows=220, reference=(0, 0, 1))
        x, forward = self.surface(np.array([0.0]), np.array([0.1750]))
        self.builder.add_stud("BrowCoin", self.to_world(x, forward + 0.0090, np.array([0.1750]))[0], (0, -1, 0.25), 0.0090, gold, ["head"])


class EnvoyOutfit(RobedOutfit, TownswomanOutfit):
    def __init__(self, builder):
        super().__init__(builder)
        self.hem = 0.060

    def build(self):
        self.build_chemise()
        self.build_dress()
        self.build_front_braid()
        self.build_collar()
        self.girdle("Belt", self.belt_height, 0.0130, 0.0090)
        self.build_chain()
        self.build_ledger()
        self.build_stockings()
        for side, label in ((1, "L"), (-1, "R")):
            self.build_sleeve(side, label)
            self.hand_material = "body_skin" if side > 0 else "gold_leaf"
            self.build_hand(side, label)
            self.build_shoe(side, label, 0.200, self.m["boots"])

    def neckline(self, theta):
        return 1.548 - 0.120 * np.exp(-((theta / 0.20) ** 2))

    def build_front_braid(self):
        heights = np.linspace(0.080, 1.415, 60)
        for sign in (1, -1):
            turn = sign * (0.050 + 0.060 * smoothstep(1.0, 0.1, heights))
            path = self.torso_point(turn, heights, 0.0075 + self.skirt_folds(turn, heights))
            self.builder.add_tube(f"FrontBraid.{sign}", path, [0.0044] * 60, self.m["second"], self.coat_weights, 8, lambda t, a: 0.0009 * np.sin(t * 600 + a), rows=320, reference=(1, 0, 0))
        for index, height in enumerate(np.linspace(1.130, 1.390, 9)):
            spot = self.torso_point(np.array(0.0), np.array(float(height)), 0.0070)
            self.builder.add_stud(f"GownButton.{index}", spot, self.normal_at(self.torso_point, 0.0, float(height)), 0.0060, self.m["steel"], self.coat_weights)

    def build_collar(self):
        across, rise = np.meshgrid(np.linspace(-1, 1, 97), np.linspace(0, 1, 16))
        theta = np.pi + across * (np.pi - 0.62)
        tall = 0.030 + 0.120 * smoothstep(1.0, 0.25, np.abs(across))
        spread = rise * (0.016 + 0.062 * smoothstep(1.0, 0.2, np.abs(across))) * (0.55 + 0.45 * rise)
        x, forward = superellipse(theta, 0.078 + spread, 0.068 + spread, 0.090 + spread, 2.1)
        points = np.stack([x, 0.004 - forward, 1.530 + tall * rise], -1)
        obj = self.builder.add_grid("FanCollar", points, self.m["dyed"], ["chest"], np.stack([theta / np.pi * 4, rise * 1.6], -1))
        self.builder.recalculate(obj)
        self.face_outward(obj)
        obj.data.materials.append(self.m["lining"])
        self.builder.apply_modifier(obj, "SOLIDIFY", thickness=0.0040, offset=0, material_offset=1)
        edge = np.concatenate([points[:, 0], points[-1, 1:-1], points[::-1, -1]])
        self.builder.add_tube("CollarBraid", edge, [0.0040] * len(edge), self.m["second"], ["chest"], 10, rows=260, reference=(0.2, 1, 0.1))

    def build_chain(self):
        angles = np.linspace(-0.80, 0.80, 25)
        heights = 1.330 + 0.160 * (np.abs(angles) / 0.80) ** 1.4
        path = self.torso_point(angles, heights, 0.0125)
        self.builder.add_tube("NeckChain", path, [0.0030] * 25, self.m["steel"], ["chest"], 8, lambda t, a: 0.0012 * np.sin(t * 2 * np.pi * 46 + 2 * a), rows=260, reference=(0, 0, 1))
        spot = self.torso_point(np.array(0.0), np.array(1.300), 0.0150)
        normal = self.normal_at(self.torso_point, 0.0, 1.300)
        angle = np.linspace(0, 2 * np.pi, 28, endpoint=False)
        circle = np.stack([np.cos(angle), np.sin(angle)], 1)
        self.builder.add_plate("SealCoin", circle * 0.029, 0.0050, spot, normal, (0, 0, 1), self.m["steel"], ["chest"], bevel=0.002)
        palm = [(-0.0090, -0.0130), (0.0060, -0.0130), (0.0095, -0.0020), (0.0090, 0.0040), (0.0060, 0.0145), (-0.0075, 0.0145), (-0.0090, 0.0030)]
        self.builder.add_plate("SealHand", palm, 0.0040, spot + normal * 0.0035, normal, (0, 0, 1), self.m["boots"], ["chest"])

    def build_ledger(self):
        angle, height = 1.05, 0.880
        spot = self.torso_point(np.array(angle), np.array(height), 0.050)
        normal = self.normal_at(self.torso_point, angle, height) * (1, 1, 0)
        normal /= np.linalg.norm(normal)
        bones = self.coat_weights
        cover = np.array([(-0.052, -0.070), (0.052, -0.070), (0.052, 0.070), (-0.052, 0.070)])
        for shift, depth, scale, material in ((0.016, 0.005, 1.0, "strap"), (0.0, 0.028, 0.93, "pages"), (-0.016, 0.005, 1.0, "strap")):
            self.builder.add_plate(f"Ledger.{shift}", cover * scale, depth, spot + normal * shift, normal, (0, 0, 1), self.m[material], bones)
        across = np.cross((0, 0, 1), normal)
        for side in (1, -1):
            for end in (1, -1):
                corner = spot + normal * 0.0195 + across * side * 0.044 + np.array([0, 0, end * 0.062])
                self.builder.add_stud(f"LedgerCorner.{side}.{end}", corner, normal, 0.0080, self.m["steel"], bones)
            top = spot + across * side * 0.034 + np.array([0, 0, 0.068])
            belt = self.torso_point(np.array(angle + side * 0.10), np.array(self.belt_height), 0.014)
            self.builder.add_tube(f"LedgerChain.{side}", [top, (top + belt) / 2, belt], [0.0030] * 3, self.m["steel"], bones, 8, lambda t, a: 0.0012 * np.sin(t * 2 * np.pi * 16 + 2 * a), rows=90)
        self.builder.add_stud("LedgerClasp", spot + normal * 0.0195, normal, 0.0125, self.m["steel"], bones)

    def build_sleeve(self, side, label):
        tight = [(0.046, 0.050), (0.044, 0.048), (0.042, 0.046), (0.040, 0.044), (0.038, 0.042), (0.035, 0.039)]
        end, along = self.add_sleeve(f"SilkSleeve.{label}", side, label, 0.45, 0.97, tight, self.m["linen"], 2.0)
        self.add_band(f"SilkCuff.{label}", end, along, 0.014, (0.0385, 0.0425), self.m["second"], [f"forearm.{label}"])
        radii = [(0.048, 0.053), (0.053, 0.058), (0.058, 0.064), (0.070, 0.082), (0.084, 0.108)]
        end, along = self.add_wide_sleeve(f"WideSleeve.{label}", side, label, [0.20, 0.38, 0.54, 0.69, 0.82], radii, self.m["dyed"])
        self.add_sleeve_rim(f"SleeveRim.{label}", side, label, end, along, radii[-1], self.m["second"])


class GildedHandEnvoyBuilder(HumanoidBuilder):
    def __init__(self):
        super().__init__("GildedHandEnvoy", Path(__file__).resolve().parent)

    def create_materials(self):
        return EnvoyMaterials(self.output_dir / "textures")

    def create_skeleton(self):
        skeleton = HumanoidSkeleton(self.name, shoulder_shift=-0.004)
        skeleton.forearm_twist = 0.5
        return skeleton

    def sculpt(self):
        EnvoyHead(self.mesh).build()
        EnvoyOutfit(self.mesh).build()

    def create_motions(self):
        return envoy_motions()


if __name__ == "__main__":
    try:
        GildedHandEnvoyBuilder().build()
    except Exception:
        traceback.print_exc()
        sys.exit(1)
