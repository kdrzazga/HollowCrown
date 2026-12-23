import math
import sys
import traceback
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from common.modelling.axeplay import axe_motions
from common.modelling.cape import Cape
from common.modelling.character import CrossbowHunterBuilder
from common.modelling.crossbowplay import CrossbowHold
from common.modelling.head import HeadSculpt
from common.modelling.keyplay import key_motions
from common.modelling.leaps import Jump
from common.modelling.motions import Run, Walk
from common.modelling.outfit import Outfit
from common.modelling.runeplay import RuneFails
from common.modelling.sculpting import MaterialLibrary, bump, fractal_noise, monotone_curve, polyline_distance, smoothstep, superellipse
from common.modelling.sneakplay import CrouchIdle, CrouchWalk
from common.modelling.swordplay import Armed
from common.modelling.wardenplay import WardenDraw, WardenStance, warden_moves
from common.modelling.weapons import Crossbow, Longsword


class AldrenMaterials(MaterialLibrary):
    def define(self):
        return super().define() | {
            "jacket": self.make("JacketLeather", (0.011, 0.017, 0.028), 0.42, normal=self.leather_normal),
            "cape": self.make("CapeWool", (0.010, 0.017, 0.032), 0.78, normal=self.cloth_normal),
            "lining": self.make("CapeLining", (0.035, 0.014, 0.018), 0.85, normal=self.cloth_normal),
            "cuirass": self.make("CuirassLeather", (0.026, 0.052, 0.086), 0.40, normal=self.leather_normal),
            "trousers": self.make("TrouserWool", (0.024, 0.026, 0.032), 0.88, normal=self.cloth_normal),
            "boots": self.make("BootLeather", (0.018, 0.016, 0.015), 0.42, normal=self.leather_normal),
            "brass": self.make("Brass", (0.560, 0.365, 0.135), 0.34, metallic=0.95),
            "gilt": self.make("HelmBand", (0.560, 0.365, 0.135), 0.34, metallic=0.95),
            "plate": self.make("PlateSteel", (0.420, 0.430, 0.450), 0.30, metallic=0.90),
            "wood": self.make("CrossbowWalnut", (0.085, 0.045, 0.022), 0.46),
            "fletching": self.make("BoltFletching", (0.500, 0.470, 0.400), 0.85),
            "string": self.make("BowString", (0.420, 0.360, 0.260), 0.85),
        }


class AldrenHead(HeadSculpt):
    def __init__(self, builder):
        super().__init__(builder)
        self.eye_glow = 0.60

    def paint_marks(self, tint, x, azimuth, z, front, scalp):
        scar = np.exp(-0.5 * ((x + 0.047 + (z - 0.085) * 0.45) / 0.0007) ** 2) * smoothstep(0.070, 0.076, z) * smoothstep(0.104, 0.097, z)
        tint(front * scar * 0.65, (0.84, 0.66, 0.60))

        lines = self.rune_lines(azimuth, z)
        tint(lines[0] * 0.85, (0.10, 0.22, 0.42))
        return lines[1][..., None] * np.array([0.10, 0.48, 1.0]) * (1 - scalp)[..., None]

    def rune_distance(self, azimuth, z):
        strokes = [
            [(56, 0.142), (62, 0.128), (62, 0.104), (70, 0.088), (70, 0.060), (78, 0.040), (78, -0.095)],
            [(62, 0.116), (70, 0.108)], [(70, 0.074), (60, 0.064)], [(78, 0.018), (94, 0.004), (94, -0.095)],
            [(78, -0.010), (62, -0.026), (62, -0.095)],
        ]
        along = [[(angle * 0.00125, height) for angle, height in stroke] for stroke in strokes]
        return polyline_distance(np.degrees(azimuth) * 0.00125, z, along)

    def rune_lines(self, azimuth, z):
        distance = self.rune_distance(azimuth, z)
        return smoothstep(0.0018, 0.0008, distance), smoothstep(0.0009, 0.0003, distance)


class AldrenOutfit(Outfit):
    def __init__(self, builder, weapon):
        super().__init__(builder, weapon)
        self.cape_bones = None
        self.sheath_clearance = 0.034
        self.drape_width = 0.46
        self.cape_heights = [1.545, 1.532, 1.508, 1.478, 1.430, 1.370, 1.250, 1.100, 0.900, 0.600, 0.240]

    def build_hand(self, side, label):
        super().build_hand(side, label)
        self.builder.add_stud(f"GraftNode.{label}", (side * 0.3590, -0.040, 0.912), (side, 0, 0.1), 0.0095, self.m["leyiron"], [f"hand.{label}"])

    def torso_shape(self, theta, z, inflate=0.0):
        keys = [0.90, 0.98, 1.06, 1.14, 1.22, 1.32, 1.40, 1.46, 1.505, 1.535, 1.560]
        width = monotone_curve(keys, [0.160, 0.168, 0.156, 0.147, 0.155, 0.176, 0.186, 0.182, 0.150, 0.095, 0.066], z) + inflate
        front = monotone_curve(keys, [0.100, 0.106, 0.102, 0.100, 0.108, 0.124, 0.130, 0.118, 0.090, 0.062, 0.050], z) + inflate
        back = monotone_curve(keys, [0.112, 0.118, 0.102, 0.094, 0.100, 0.116, 0.122, 0.118, 0.104, 0.088, 0.074], z) + inflate
        x, forward = superellipse(theta, width, front, back, 2.5)
        return x, forward

    def torso_point(self, theta, z, lift=0.0):
        x, forward = self.torso_shape(theta, z, 0.004 + lift)
        ax, facing = np.abs(x), smoothstep(0.1, 0.5, np.cos(theta))
        relief = 0.013 * bump(ax - 0.068, z - 1.385, 0.042, 0.036)
        relief -= 0.006 * np.exp(-0.5 * ((z - 1.335 + 0.10 * ax) / 0.008) ** 2) * smoothstep(0.15, 0.10, ax)
        relief -= 0.005 * np.exp(-0.5 * (ax / 0.010) ** 2) * smoothstep(1.10, 1.16, z) * smoothstep(1.45, 1.41, z)
        for row in (1.295, 1.245, 1.195):
            relief += 0.006 * bump(ax - 0.034, z - row, 0.020, 0.017)
        relief -= 0.004 * np.exp(-0.5 * ((ax - 0.072 - (z - 1.2) * 0.12) / 0.007) ** 2) * smoothstep(1.10, 1.15, z) * smoothstep(1.34, 1.30, z)
        return np.stack([x, -(forward + relief * facing), np.broadcast_to(z, x.shape)], -1)

    def build(self):
        self.build_torso()
        self.build_belts()
        self.build_skirt()
        self.build_cape()
        self.build_collar()
        for side, label in ((1, "L"), (-1, "R")):
            self.build_arm(side, label)
            self.build_hand(side, label)
            self.build_leg(side, label)
        self.build_hangers()

    def build_torso(self):
        theta, z = np.meshgrid(np.linspace(-np.pi, np.pi, 112, endpoint=False), np.linspace(0.985, 1.56, 80))
        obj = self.builder.add_grid("Cuirass", self.torso_point(theta, z), self.m["cuirass"], self.torso_bones, wrap=True)
        self.builder.recalculate(obj)
        theta, rise = np.meshgrid(np.linspace(-np.pi, np.pi, 64, endpoint=False), np.linspace(0, 1, 26))
        fold = 0.0022 * np.sin(rise * np.pi * 7 + 0.7 * np.sin(theta * 2))
        x, forward = superellipse(theta, 0.0685 + fold - 0.002 * rise, 0.0600 + fold, 0.0860 + fold, 2.0)
        points = np.stack([x, -(forward - 0.012 * (1 - rise)), 1.525 + rise * (0.066 + 0.012 * (1 - np.cos(theta)) / 2)], -1)
        obj = self.builder.add_grid("NeckCloth", points, self.m["cloth"], ["chest", "neck"], wrap=True)
        self.builder.recalculate(obj)
        for index, height in enumerate(np.linspace(1.215, 1.425, 8)):
            self.add_clasp(index, float(height))

    def add_clasp(self, index, height):
        point = self.torso_point(np.array(0.0), np.array(height), 0.006)
        normal = self.normal_at(self.torso_point, 0.0, height)
        outline = [(-0.019, -0.003), (-0.015, -0.006), (0.015, -0.006), (0.019, -0.003), (0.019, 0.003), (0.015, 0.006), (-0.015, 0.006), (-0.019, 0.003)]
        self.builder.add_plate(f"Clasp.{index}", outline, 0.006, point, normal, (0, 0, 1), self.m["steel"], self.torso_bones)
        for side in (-1, 1):
            self.builder.add_stud(f"ClaspStud.{index}.{side}", point + np.array([side * 0.0125, 0, 0]) + normal * 0.003, normal, 0.0035, self.m["steel"], self.torso_bones)

    def build_belts(self):
        for index, (height, half, lift) in enumerate(((1.165, 0.019, 0.005), (1.095, 0.019, 0.005), (1.010, 0.025, 0.010))):
            self.add_belt(f"Belt.{index}", height, half, lift)
            for offset in ((-0.034, 0.034) if index < 2 else (0.0,)):
                self.add_buckle(f"{index}.{offset:+.3f}", offset, height, lift, 0.026 if index < 2 else 0.034)
            for offset in (-0.085, -0.072, 0.072, 0.085):
                angle = offset / 0.115
                point = self.torso_point(np.array(angle), np.array(height), lift + 0.003)
                self.builder.add_stud(f"BeltStud.{index}.{offset}", point, self.normal_at(self.torso_point, angle, height), 0.004, self.m["steel"], self.torso_bones)

    def cape_point(self, along, around):
        keys = np.array([0, 0.04, 0.09, 0.13, 0.17, 0.22, 0.31, 0.43, 0.57, 0.77, 1.0])
        z = monotone_curve(keys, self.cape_heights, along)
        width = monotone_curve(keys, [0.078, 0.118, 0.172, 0.200, 0.226, 0.240, 0.250, 0.262, 0.285, 0.325, 0.375], along)
        front = monotone_curve(keys, [0.066, 0.092, 0.118, 0.130, 0.130, 0.130, 0.130, 0.130, 0.130, 0.130, 0.130], along)
        back = monotone_curve(keys, [0.096, 0.112, 0.130, 0.142, 0.152, 0.156, 0.158, 0.164, 0.182, 0.222, 0.275], along)
        reach = monotone_curve(keys, [2.64, 2.62, 2.50, 1.75, 1.12, 1.02, 1.00, 1.00, 1.02, 1.06, 1.10], along)
        power = monotone_curve(keys, [2.2, 2.3, 2.4, 2.7, 3.0, 3.0, 3.0, 2.9, 2.7, 2.5, 2.3], along)
        theta = np.pi + reach * around
        x, forward = superellipse(theta, width, front, back, power)
        drape = smoothstep(0.16, 1.0, along)
        wave = np.sin(around * 15 + 0.9 * np.sin(around * 4 + along * 1.5))
        folds = (0.026 * np.sign(wave) * np.abs(wave) ** 0.8 + 0.008 * np.sin(around * 33 + 1.1 + along * 2)) * drape
        gathers = 0.0035 * np.sin(around * 24 + 0.6) * smoothstep(0.07, 0.16, along) * (1 - drape)
        scale = 1 + (folds + gathers) / 0.24
        hem = 0.010 * np.sin(around * 15 + 0.4) * smoothstep(0.85, 1.0, along)
        return self.rest_on_sheath(x * scale, -forward * scale, z + hem)

    def rest_on_sheath(self, x, y, z):
        mouth, tip = self.weapon.mouth, self.weapon.tip
        t = np.clip((mouth[2] - z) / (mouth[2] - tip[2]), 0, 1)
        sheath_x = mouth[0] + t * (tip[0] - mouth[0])
        sheath_y = mouth[1] + t * (tip[1] - mouth[1])
        ridge = np.hypot(sheath_x, sheath_y) + self.sheath_clearance - 0.20 * np.clip(tip[2] - z, 0, None)
        radius = np.hypot(x, y)
        offset = np.arctan2(y, x) - np.arctan2(sheath_y, sheath_x)
        tension = 0.017 * (1 + np.sin(offset * 21 + z * 7 + 0.8 * np.sin(z * 11))) * smoothstep(0.05, 0.25, np.abs(offset))
        tent = (ridge + tension) * np.exp(-np.abs(offset / self.drape_width) ** 2.2)
        sharpness = 70.0
        draped = np.logaddexp(radius * sharpness, tent * sharpness) / sharpness
        push = (draped - radius) * smoothstep(0.95, 0.78, z)
        stretch = 1 + push / radius
        return np.stack([x * stretch, y * stretch, z + 0.20 * push], -1)

    def build_cape(self):
        bones = self.cape_bones
        along = np.r_[np.linspace(0, 0.22, 24, endpoint=False), np.linspace(0.22, 1, 46)]
        grid_around, grid_along = np.meshgrid(np.linspace(-1, 1, 121), along)
        points = self.cape_point(grid_along, grid_around)
        obj = self.builder.add_grid("Cape", points, self.m["cape"], bones)
        self.face_outward(obj)
        obj.data.materials.append(self.m["lining"])
        self.builder.apply_modifier(obj, "SOLIDIFY", thickness=0.005, offset=-1, material_offset=1)
        for column, label in ((0, "R"), (-1, "L")):
            edge = points[::2, column]
            self.builder.add_tube(f"CapeEdge.{label}", edge, [0.0042] * len(edge), self.m["strap"], bones, segments=8, rows=110)
        hem = points[-1, ::2]
        self.builder.add_tube("CapeHem", hem, [0.0042] * len(hem), self.m["strap"], bones, segments=8, rows=180, reference=(0, 0, 1))
        self.build_cape_fastening()

    def build_cape_fastening(self):
        angles = np.linspace(-0.62, 0.62, 13)
        for strand, (drop, sag) in enumerate(((1.496, 0.020), (1.484, 0.036))):
            heights = drop - sag * (1 - (angles / 0.62) ** 2)
            path = np.array([self.torso_point(np.array(a), np.array(h), 0.010) for a, h in zip(angles, heights)])

            def links(t, angle):
                return 0.0011 * np.sin(t * 2 * np.pi * 26 + 2 * angle)

            self.builder.add_tube(f"CapeChain.{strand}", path, [0.0030] * len(path), self.m["steel"], ["chest"], segments=8, displace=links, rows=160, reference=(0, 0, 1))
        corners = np.radians(np.arange(8) * 45 + 22.5)
        octagon = np.stack([np.cos(corners), np.sin(corners)], 1) * 0.021
        for sign in (1, -1):
            angle = sign * 0.64
            point = self.torso_point(np.array(angle), np.array(1.490), 0.016)
            normal = self.normal_at(self.torso_point, angle, 1.470)
            self.builder.add_plate(f"CapeBrooch.{sign}", octagon, 0.008, point, normal, (0, 0, 1), self.m["steel"], ["chest"], bevel=0.003)
            self.builder.add_stud(f"CapeBroochGem.{sign}", point + normal * 0.003, normal, 0.0095, self.m["leyiron"], ["chest"])

    def build_skirt(self):
        bones = self.skirt_weights
        theta, drop = np.meshgrid(np.linspace(-np.pi, np.pi, 128, endpoint=False), np.linspace(0, 1, 22))
        width = 0.170 + 0.056 * drop**0.8
        front = 0.112 + 0.052 * drop**0.8
        back = 0.122 + 0.044 * drop**0.8
        x, forward = superellipse(theta, width, front, back, 2.4)
        pleats = 1 + 0.030 * drop * np.sin(theta * 14 + 0.5 * np.sin(theta * 3))
        points = np.stack([x * pleats, -forward * pleats, 1.015 - 0.245 * drop], -1)
        obj = self.builder.add_grid("Skirt", points, self.m["cuirass"], bones, wrap=True)
        self.builder.recalculate(obj)
        self.builder.apply_modifier(obj, "SOLIDIFY", thickness=0.005, offset=-1)
        hem = np.concatenate([points[-1, ::2], points[-1, :1]])
        self.builder.add_tube("SkirtHem", hem, [0.0042] * len(hem), self.m["strap"], bones, segments=8, rows=190, reference=(0, 0, 1))

    def build_collar(self):
        rise, around = np.meshgrid(np.linspace(0, 1, 22), np.linspace(-1, 1, 91), indexing="ij")
        theta = around * (np.pi - 0.50) + np.pi
        turn = np.abs(around)
        height = 0.088 - 0.012 * turn**2 + 0.022 * smoothstep(0.80, 1.0, turn)
        flare = 0.004 + 0.026 * rise**1.5 + 0.020 * smoothstep(0.75, 1.0, turn) * rise
        x, forward = superellipse(theta, 0.088 + flare, 0.078 + flare, 0.104 + flare, 2.1)
        points = np.stack([x, -forward, 1.522 + rise * height + 0.008 * np.cos(theta + np.pi)], -1)
        obj = self.builder.add_grid("CapeCollar", points, self.m["jacket"], ["chest"])
        score = sum(p.normal.dot(Vector((p.center.x, p.center.y, 0))) * p.area for p in obj.data.polygons)
        if score < 0:
            obj.data.flip_normals()
        self.builder.apply_modifier(obj, "SOLIDIFY", thickness=0.007, offset=-1)
        rim = points[-1][::5]
        self.builder.add_tube("CollarRim", rim, [0.0046] * len(rim), self.m["strap"], ["chest"], segments=8, rows=90, reference=(0, 0, 1))
        for side in (1, -1):
            for index, level in enumerate((4, 11, 18)):
                point = points[level, 86 if side > 0 else 4]
                self.builder.add_stud(f"CollarStud.{side}.{index}", point, (point[0], point[1], 0), 0.0055, self.m["steel"], ["chest"])

    def build_arm(self, side, label):
        bones = self.arm_sets[label]
        radii = [(0.055, 0.062), (0.061, 0.068), (0.061, 0.066), (0.052, 0.056), (0.050, 0.053), (0.044, 0.046)]

        def creases(t, angle):
            elbow = np.exp(-0.5 * ((t - 0.56) / 0.11) ** 2)
            inner = 0.35 + 0.65 * smoothstep(-0.6, 0.8, np.sin(angle) * -1)
            rings = np.sin(t * 62 + 2.6 * np.sin(angle + 0.6) + 1.5 * np.sin(t * 23)) * 0.0026 * elbow * inner
            return (rings + 0.0085 * fractal_noise(np.cos(angle) * 1.6 + t * 4 + 5, t * 9 + np.sin(angle) * 2.2, 3, 4 + side)) * smoothstep(0.69, 0.61, t) * smoothstep(0.24, 0.36, t)

        self.builder.add_tube(f"Sleeve.{label}", self.arm_path(side), radii, self.m["jacket"], bones, 40, creases, rows=96)
        cuff = np.array([(side * 0.293, 0.011, 1.145), (side * 0.311, -0.005, 1.065), (side * 0.332, -0.026, 0.975)])
        self.builder.add_tube(f"Bracer.{label}", cuff, [(0.0545, 0.0575), (0.0525, 0.0550), (0.0490, 0.0510)], self.m["cuirass"], bones, 40, rows=12)
        for index, t in enumerate((0.10, 0.50, 0.90)):
            centre = cuff[0] + (cuff[2] - cuff[0]) * t
            self.builder.add_tube(f"BracerStrap.{label}.{index}", [centre - (cuff[2] - cuff[0]) * 0.05, centre + (cuff[2] - cuff[0]) * 0.05], [(0.0575 - 0.0055 * t, 0.0605 - 0.0065 * t)] * 2, self.m["strap"], bones, 40, rows=4)
        self.build_pauldron(side, label)
        if side > 0:
            self.build_emblem()

    def build_pauldron(self, side, label):
        bones = [f"clavicle.{label}", f"upper_arm.{label}"]
        for layer in range(3):
            spread, tilt = np.meshgrid(np.linspace(-1, 1, 30), np.linspace(0, 1, 12))
            centre = np.array([side * (0.180 + layer * 0.016), 0.012, 1.444 - layer * 0.034])
            radius = 0.084 - layer * 0.001
            start, end = 1.95 - layer * 0.50, 0.55 - layer * 0.28
            lift = start + (end - start) * tilt
            phi = spread * (1.25 + 0.10 * layer)
            x = centre[0] + side * radius * np.cos(lift) * np.cos(phi)
            y = centre[1] + radius * 1.12 * np.sin(phi) * (0.75 + 0.25 * np.cos(lift))
            z = centre[2] + radius * np.sin(lift) * (0.72 + 0.28 * np.cos(phi)) - 0.006 * np.abs(spread) ** 3
            points = np.stack([x, y, z], -1)
            obj = self.builder.add_grid(f"Pauldron.{label}.{layer}", points, self.m["cuirass"], bones)
            score = sum(p.normal.dot(p.center - Vector(centre)) * p.area for p in obj.data.polygons)
            if score < 0:
                obj.data.flip_normals()
            self.builder.apply_modifier(obj, "SOLIDIFY", thickness=0.005, offset=1)
            edge = points[-1][::3]
            self.builder.add_tube(f"PauldronEdge.{label}.{layer}", edge, [0.0042] * len(edge), self.m["steel"], bones, 8, rows=40, reference=(0, 0, 1))
            for index in (3, 10, 19, 26):
                point = points[8, index]
                self.builder.add_stud(f"PauldronStud.{label}.{layer}.{index}", point + (point - centre) / np.linalg.norm(point - centre) * 0.005, point - centre, 0.0042, self.m["steel"], bones)

    def lantern_mask(self, size):
        ys, xs = np.mgrid[0:size, 0:size] / (size - 1) * 2 - 1
        radius = np.hypot(xs, ys)
        mask = (np.abs(radius - 0.88) < 0.055).astype(float)
        body = (np.abs(xs) < 0.30 - 0.06 * ys) & (np.abs(ys + 0.08) < 0.36)
        pane = (np.abs(xs) < 0.22 - 0.06 * ys) & (np.abs(ys + 0.08) < 0.28)
        mask = np.maximum(mask, body & ~pane)
        mask = np.maximum(mask, (np.abs(ys - 0.36) < 0.05) & (np.abs(xs) < 0.36))
        mask = np.maximum(mask, (np.abs(ys + 0.52) < 0.06) & (np.abs(xs) < 0.38))
        mask = np.maximum(mask, (np.abs(np.hypot(xs, ys - 0.52) - 0.14) < 0.035) & (ys > 0.40))
        flame = (np.abs(xs) < 0.11 * np.sqrt(np.clip(1 - ((ys + 0.10) / 0.22) ** 2, 0, 1))) & (np.abs(ys + 0.10) < 0.22)
        return np.maximum(mask, flame)

    def build_emblem(self):
        size = 512
        mask = self.lantern_mask(size)
        pixels = np.concatenate([np.broadcast_to(np.array([0.60, 0.72, 0.86]), (size, size, 3)), mask[..., None]], -1)
        material = self.m.make("LanternEmblem", (1, 1, 1), 0.6, colour_map=self.m.save_image("lantern_emblem", pixels), alpha=True)
        sleeve = self.builder.tube_points(self.arm_path(1), [(0.0715, 0.0755), (0.0715, 0.0790), (0.0655, 0.0705), (0.0565, 0.0605), (0.054, 0.057), (0.048, 0.050)], 160, rows=200)
        outermost = int(np.argmax(sleeve[75, :, 0]))
        strip = np.take(sleeve[62:93:2], np.arange(outermost - 16, outermost + 17, 2) % 160, axis=1)
        if strip[0, 0, 1] > strip[0, -1, 1]:
            strip = strip[:, ::-1]
        u, v = np.meshgrid(np.linspace(0, 1, strip.shape[1]), np.linspace(1, 0, strip.shape[0]))
        obj = self.builder.add_grid("LanternEmblem", strip, material, self.arm_sets["L"], np.stack([u, v], -1))
        if sum((p.normal * p.area for p in obj.data.polygons), Vector()).x < 0:
            obj.data.flip_normals()

    def sheath_contact(self, points):
        x, y, z = points[..., 0], points[..., 1], points[..., 2]
        mouth, tip = self.weapon.mouth, self.weapon.tip
        t = np.clip((mouth[2] - z) / (mouth[2] - tip[2]), 0, 1)
        bearing = np.arctan2(mouth[1] + t * (tip[1] - mouth[1]), mouth[0] + t * (tip[0] - mouth[0]))
        near = np.exp(-np.abs((np.arctan2(y, x) - bearing) / 0.30) ** 2.6)
        return near * smoothstep(0.90, 0.76, z)


class AldrenBreastplate:
    def __init__(self, builder, outfit):
        self.builder = builder
        self.outfit = outfit
        self.bones = ["spine", "chest"]

    def build(self):
        steel, plate = self.builder.materials["steel"], self.builder.materials["plate"]
        theta, z = np.meshgrid(np.linspace(-1.95, 1.95, 72), np.linspace(1.075, 1.465, 40))
        points = self.outfit.torso_point(theta, z, 0.026)
        shell = self.builder.add_grid("Breastplate", points, plate, self.bones)
        if sum(p.normal.dot(Vector((p.center.x, p.center.y, 0))) * p.area for p in shell.data.polygons) < 0:
            shell.data.flip_normals()
        self.builder.apply_modifier(shell, "SOLIDIFY", thickness=0.004, offset=-1)
        for name, row in (("Top", -1), ("Bottom", 0)):
            rim = points[row][::3]
            self.builder.add_tube(f"Breastplate.Rim{name}", rim, [0.0050] * len(rim), steel, self.bones, 8, rows=60, reference=(0, 0, 1))
        ridge = points[:, 36][::4]
        self.builder.add_tube("Breastplate.Ridge", ridge, [0.0045] * len(ridge), steel, self.bones, 8, rows=40, reference=(0, -1, 0))
        for index, column in enumerate((2, 69)):
            for level in (8, 20, 32):
                point = points[level, column]
                self.builder.add_stud(f"Breastplate.Rivet.{index}.{level}", point, (point[0], point[1], 0), 0.0055, steel, self.bones)


class AldrenVeyBuilder(CrossbowHunterBuilder):
    def __init__(self):
        super().__init__("AldrenVey", Path(__file__).resolve().parent)
        self.armour = ("Breastplate", "NasalHelm")
        self.separate_groups = (*self.separate_groups, *self.armour)

    def bake_passes(self):
        armour = [mesh for mesh in self.meshes if any(mesh.name == f"{self.name}_{piece}" for piece in self.armour)]
        body = [mesh for mesh in self.meshes if mesh not in armour]
        return [(body, armour), (armour, [])]

    def create_materials(self):
        return AldrenMaterials(self.output_dir / "textures")

    def create_weapon(self):
        return Longsword(mouth=(0.228, -0.100, 1.050), direction=(0.080, 0.600, -0.796), flat_hint=(1, 0, 0))

    def create_crossbow(self):
        return Crossbow(handle=(-0.120, 0.272, 1.450), barrel=(-0.10, 0.05, -1.0), up=(-0.10, -1.0, 0.0))

    def create_skeleton(self):
        skeleton = super().create_skeleton()
        skeleton.forearm_twist = 0.5
        return skeleton

    def create_motions(self):
        return [
            *super().create_motions(), CrouchIdle(), CrouchWalk(), Jump(),
            Armed(CrouchIdle(), CrossbowHold(), "crouch_idle_crossbow"), Armed(CrouchWalk(), CrossbowHold(), "crouch_walk_crossbow"), *key_motions(), RuneFails(),
            *axe_motions(Walk(), Run(), self.girth),
        ]

    def create_draw(self):
        return WardenDraw(self.weapon.blade_length, self.girth)

    def create_stance(self):
        return WardenStance()

    def create_fight_moves(self):
        return warden_moves()

    def sculpt(self):
        AldrenHead(self.mesh).build()
        outfit = AldrenOutfit(self.mesh, self.weapon)
        self.cape = Cape(outfit.cape_point, self.skeleton, outfit.sheath_contact)
        outfit.cape_bones = self.cape.weights
        outfit.build()
        AldrenBreastplate(self.mesh, outfit).build()
        self.build_helm()

    def build_helm(self):
        from CrownSoldier.build_crown_soldier import SoldierHeadgear
        SoldierHeadgear(self.mesh).build_helm()


if __name__ == "__main__":
    try:
        AldrenVeyBuilder().build()
    except Exception:
        traceback.print_exc()
        sys.exit(1)
