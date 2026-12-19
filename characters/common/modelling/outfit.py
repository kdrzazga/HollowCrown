import math

import bpy
import numpy as np
from mathutils import Vector

from common.modelling.sculpting import fractal_noise, smoothstep, tear_depth


class Outfit:
    def __init__(self, builder, weapon):
        self.builder = builder
        self.weapon = weapon
        self.m = builder.materials
        self.torso_bones = ["hips", "spine", "chest"]
        self.arm_sets = {s: [f"clavicle.{s}", f"upper_arm.{s}", f"forearm.{s}"] for s in "LR"}
        self.arm_shift = 0.0
        self.leg_bulk = 1.0
        self.hand_material = "strap"

    def build(self):
        raise NotImplementedError

    def torso_point(self, theta, z, lift=0.0):
        raise NotImplementedError

    def bulk(self, radii):
        return [(wide * self.leg_bulk, deep * self.leg_bulk) for wide, deep in radii]

    def normal_at(self, function, theta, z):
        step = 0.004
        around = function(theta + step, z) - function(theta - step, z)
        upward = function(theta, z + step) - function(theta, z - step)
        normal = np.cross(around, upward)
        normal /= np.linalg.norm(normal)
        outward = np.array([math.sin(theta), -math.cos(theta), 0])
        return normal if normal @ outward > 0 else -normal

    def add_belt(self, name, height, half, lift, segments=96):
        profile = [(-half, -0.010), (-half, 0.0), (-half + 0.003, 0.003), (half - 0.003, 0.003), (half, 0.0), (half, -0.010)]
        theta = np.linspace(-np.pi, np.pi, segments, endpoint=False)
        points = np.stack([self.torso_point(theta, np.full(segments, height) + dz, lift + out) for dz, out in profile])
        base = self.torso_point(theta, np.full(segments, height), lift)
        points[:, :, 1] += base[None, :, 1] - points[:, :, 1].mean(0)[None]
        self.builder.recalculate(self.builder.add_grid(name, points, self.m["strap"], self.torso_bones, wrap=True))

    def add_buckle(self, label, offset, height, lift, size):
        angle = offset / 0.115
        point = self.torso_point(np.array(angle), np.array(height), lift + 0.007)
        normal = self.normal_at(self.torso_point, angle, height)
        corners = np.radians(np.arange(8) * 45 + 22.5)
        octagon = np.stack([np.cos(corners), np.sin(corners)], 1)
        self.builder.add_plate(f"Buckle.{label}", octagon * size, 0.007, point, normal, (0, 0, 1), self.m["steel"], self.torso_bones, hole=octagon * size * 0.58)
        bar = [(-size * 0.9, -0.003), (size * 0.9, -0.003), (size * 0.9, 0.003), (-size * 0.9, 0.003)]
        self.builder.add_plate(f"BuckleBar.{label}", bar, 0.006, point + normal * 0.002, normal, (0, 0, 1), self.m["steel"], self.torso_bones, bevel=0.001)

    def face_outward(self, obj):
        score = 0.0
        for polygon in obj.data.polygons:
            outward = Vector((polygon.center.x, polygon.center.y, max(polygon.center.z - 1.48, 0) * 4))
            score += polygon.normal.dot(outward) * polygon.area
        if score < 0:
            obj.data.flip_normals()

    def finish_cloth(self, obj, thickness=0.0030):
        self.builder.weld(obj)
        self.builder.recalculate(obj)
        self.face_outward(obj)
        self.builder.apply_modifier(obj, "SOLIDIFY", thickness=thickness, offset=-1)

    def add_ragged_tube(self, name, path, radii, material, bones, tatter, seed, segments=26, rows=16, displace=None):
        points = self.builder.tube_points(path, radii, segments, displace, rows)
        ends = (1 - tatter * tear_depth(np.linspace(0, 2 * np.pi, segments, endpoint=False), seed)) * (rows - 1)
        at = np.linspace(0, 1, rows)[:, None] * ends[None, :]
        low = np.minimum(at.astype(int), rows - 2)
        share = (at - low)[..., None]
        columns = np.arange(segments)[None, :]
        points = points[low, columns] * (1 - share) + points[low + 1, columns] * share
        obj = self.builder.add_grid(name, points, material, bones, wrap=True)
        self.builder.recalculate(obj)
        centres = points.mean(1)
        score = sum(polygon.normal.dot(polygon.center - Vector(centres[polygon.index // segments])) for polygon in obj.data.polygons)
        if score < 0:
            obj.data.flip_normals()
        self.builder.apply_modifier(obj, "SOLIDIFY", thickness=0.0030, offset=-1)

    def arm_path(self, side):
        path = np.array([(side * 0.165, 0.008, 1.478), (side * 0.205, 0.012, 1.440), (side * 0.243, 0.020, 1.330), (side * 0.274, 0.024, 1.215), (side * 0.306, 0.000, 1.090), (side * 0.330, -0.024, 0.985)])
        path[:, 0] += side * self.arm_shift
        return path

    def fuse(self, name, objects, material, bones, voxel, smooth_steps):
        bpy.ops.object.select_all(action="DESELECT")
        for obj in objects:
            obj.select_set(True)
        merged = objects[0]
        bpy.context.view_layer.objects.active = merged
        self.builder.parts = [part for part in self.builder.parts if part[0] not in objects]
        bpy.ops.object.join()
        self.builder.apply_modifier(merged, "REMESH", mode="VOXEL", voxel_size=voxel)
        self.builder.apply_modifier(merged, "SMOOTH", factor=0.5, iterations=smooth_steps)
        self.builder.apply_modifier(merged, "DECIMATE", ratio=0.22 * self.builder.detail)
        vertices = [tuple(v.co) for v in merged.data.vertices]
        faces = [tuple(p.vertices) for p in merged.data.polygons]
        bpy.data.objects.remove(merged)
        return self.builder.add_mesh(name, vertices, faces, material, bones)

    def build_hand(self, side, label):
        def place(points):
            return [(side * (x + self.arm_shift), y, z) for x, y, z in points]

        bones = [f"hand.{label}", f"fingers.{label}", f"fingertips.{label}", f"thumb.{label}"]
        pieces = [
            self.builder.add_tube("palm", place([(0.326, -0.020, 1.010), (0.334, -0.030, 0.965), (0.340, -0.038, 0.925), (0.344, -0.043, 0.880), (0.345, -0.045, 0.862)]), [(0.029, 0.034), (0.024, 0.031), (0.019, 0.042), (0.017, 0.044), (0.012, 0.038)], self.m[self.hand_material], bones, 24)
        ]
        fingers = [(-0.078, 0.0100, 0.076), (-0.055, 0.0105, 0.084), (-0.032, 0.0100, 0.078), (-0.011, 0.0088, 0.062)]
        for y, radius, length in fingers:
            path = [(0.344, y, 0.885), (0.346, y - 0.002, 0.865), (0.345, y - 0.005, 0.865 - length * 0.45), (0.336, y - 0.007, 0.865 - length * 0.80), (0.326, y - 0.008, 0.865 - length)]
            pieces.append(self.builder.add_tube("finger", place(path), [radius, radius * 1.06, radius * 0.96, radius * 0.88, radius * 0.60], self.m[self.hand_material], bones, 14))
        thumb = [(0.336, -0.050, 0.935), (0.330, -0.078, 0.912), (0.324, -0.095, 0.882), (0.319, -0.101, 0.855)]
        pieces.append(self.builder.add_tube("thumb", place(thumb), [0.0150, 0.0135, 0.0115, 0.0070], self.m[self.hand_material], bones, 14))
        self.fuse(f"Glove.{label}", pieces, self.m[self.hand_material], bones, 0.0028, 4)
        self.build_knuckles(side, bones[0], [y for y, *_ in fingers])

    def build_knuckles(self, side, bone, places):
        for index, y in enumerate(places):
            self.builder.add_stud(f"Knuckle.{bone[-1]}.{index}", (side * (0.3555 + self.arm_shift), y, 0.876), (side, 0, 0.2), 0.0065, self.m["steel"], [bone])

    def build_leg(self, side, label):
        bones = ["hips", f"thigh.{label}", f"shin.{label}"]

        def wrinkles(t, angle):
            knee = np.exp(-0.5 * ((t - 0.80) / 0.10) ** 2)
            return np.sin(t * 48 + 2.4 * np.sin(angle)) * 0.0024 * knee + 0.009 * fractal_noise(np.cos(angle) * 2 + 3, t * 10 + np.sin(angle) * 2, 3, 30 + side)

        thigh = [(side * 0.078, 0.004, 0.965), (side * 0.092, 0.000, 0.880), (side * 0.103, -0.004, 0.720), (side * 0.115, -0.006, 0.530), (side * 0.120, 0.006, 0.420)]
        self.builder.add_tube(f"Trousers.{label}", thigh, self.bulk([(0.088, 0.104), (0.092, 0.104), (0.079, 0.087), (0.060, 0.064), (0.056, 0.062)]), self.m["trousers"], bones, 36, wrinkles, rows=70)
        shin = self.builder.add_tube("shaft", [(side * 0.116, -0.004, 0.500), (side * 0.120, 0.008, 0.400), (side * 0.125, 0.018, 0.260), (side * 0.130, 0.024, 0.130), (side * 0.131, 0.020, 0.050)], [(0.069, 0.074), (0.067, 0.073), (0.057, 0.061), (0.047, 0.053), (0.044, 0.058)], self.m["boots"], bones, 36)
        foot = self.add_foot(side, self.m["boots"], bones)
        boot_bones = [f"shin.{label}", f"foot.{label}"]
        self.fuse(f"Boot.{label}", [shin, foot], self.m["boots"], boot_bones, 0.006, 5)
        self.build_sole(side, label, boot_bones)
        self.build_boot_straps(side, label, boot_bones)

    def add_foot(self, side, material, bones):
        return self.builder.add_tube("foot", [(side * 0.129, 0.078, 0.046), (side * 0.130, 0.060, 0.048), (side * 0.131, 0.010, 0.056), (side * 0.136, -0.060, 0.050), (side * 0.143, -0.125, 0.040), (side * 0.148, -0.175, 0.032), (side * 0.150, -0.198, 0.026)], [(0.020, 0.030), (0.036, 0.044), (0.042, 0.052), (0.046, 0.044), (0.051, 0.034), (0.042, 0.026), (0.018, 0.014)], material, bones, 28, reference=(0, 0, 1))

    def build_sole(self, side, label, bones):
        angle = np.linspace(0, 2 * np.pi, 36, endpoint=False)
        contour = [(0.129, 0.085, 0.040), (0.130, 0.020, 0.046), (0.136, -0.060, 0.050), (0.143, -0.130, 0.053), (0.150, -0.205, 0.022)]
        ys = [p[1] for p in contour][::-1]
        wave = -0.060 + 0.148 * np.cos(angle)
        mid = np.interp(wave, ys, [p[0] for p in contour][::-1])
        half = 0.053 * np.abs(np.sin(angle)) ** 0.75 * np.where(wave > 0.0, 0.84, 1.0)
        outline = np.stack([side * mid + np.sign(np.sin(angle)) * half, wave], -1)
        sole = np.stack([np.concatenate([outline, np.full((36, 1), height)], 1) for height in (0.0, 0.016, 0.020)])
        obj = self.builder.add_grid(f"Sole.{label}", sole, self.m["strap"], bones, wrap=True, cap_start=True, cap_end=True)
        self.builder.recalculate(obj)

    def build_boot_straps(self, side, label, boot_bones):
        for index, (height, wide, deep, y) in enumerate(((0.455, 0.0715, 0.0775, 0.002), (0.300, 0.0635, 0.0690, 0.015), (0.150, 0.0520, 0.0580, 0.023))):
            x = side * float(np.interp(height, [0.13, 0.26, 0.40, 0.50], [0.130, 0.125, 0.120, 0.116]))
            self.builder.add_tube(f"BootStrap.{label}.{index}", [(x, y, height - 0.013), (x, y, height + 0.013)], [(wide, deep)] * 2, self.m["strap"], boot_bones, 36, rows=4)
            self.builder.add_plate(f"BootBuckle.{label}.{index}", [(-0.014, -0.016), (0.014, -0.016), (0.014, 0.016), (-0.014, 0.016)], 0.006, (x, y - deep - 0.002, height), (0, -1, 0), (0, 0, 1), self.m["steel"], boot_bones, hole=[(-0.008, -0.010), (0.008, -0.010), (0.008, 0.010), (-0.008, 0.010)])

    def skirt_weights(self, points):
        legs = 0.97 * smoothstep(1.0, 0.90, points[:, 2])
        left = smoothstep(-0.07, 0.07, points[:, 0])
        return {"hips": 1 - legs, "thigh.L": legs * left, "thigh.R": legs * (1 - left)}

    def build_hangers(self):
        for index, reach in enumerate(self.weapon.band_positions()):
            self.build_hanger(index, self.weapon.mouth + self.weapon.axis * reach, self.weapon.flat)

    def hanger_weights(self, points):
        share = smoothstep(0.188, 0.222, points[:, 0])
        return {"hips": 1 - share, "sheath": share}

    def build_hanger(self, index, band, outward):
        angle = (1.25, 1.95)[index]
        belt = self.torso_point(np.array(angle), np.array(1.010), 0.014)
        normal = self.normal_at(self.torso_point, angle, 1.010)
        anchor = band - outward * 0.014
        middle = (belt + anchor) / 2 + normal * 0.012 - np.array([0, 0, 0.008])
        path = [belt + np.array([0, 0, 0.020]), belt + normal * 0.004, middle, anchor]
        self.builder.add_tube(f"Hanger.{index}", path, [(0.0110, 0.0030)] * 4, self.m["strap"], self.hanger_weights, 12, rows=24, reference=tuple(normal))
        self.builder.add_stud(f"HangerStud.{index}", belt + normal * 0.006, normal, 0.0065, self.m["steel"], ["hips"])
