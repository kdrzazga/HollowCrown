import bpy
import numpy as np

from common.modelling.sculpting import bump, fractal_noise, smoothstep
from common.modelling.skeleton import Limb, Skeleton


class HoundSkeleton(Skeleton):
    def __init__(self, name):
        super().__init__(name)
        self.loose_parts = ("neck", "tail1")
        self.add_bone("hips", (0, 0.290, 0.640), (0, 0.110, 0.650))
        self.add_bone("spine", (0, 0.110, 0.650), (0, -0.090, 0.640), "hips")
        self.add_bone("chest", (0, -0.090, 0.640), (0, -0.330, 0.660), "spine")
        self.add_bone("neck", (0, -0.330, 0.660), (0, -0.510, 0.820), "chest")
        self.add_bone("head", (0, -0.510, 0.820), (0, -0.770, 0.825), "neck")
        self.add_bone("jaw", (0, -0.575, 0.795), (0, -0.755, 0.760), "head")
        self.add_bone("tail1", (0, 0.375, 0.660), (0, 0.470, 0.600), "hips")
        self.add_bone("tail2", (0, 0.470, 0.600), (0, 0.545, 0.490), "tail1")
        self.add_bone("tail3", (0, 0.545, 0.490), (0, 0.600, 0.390), "tail2")
        for label, sign in (("L", 1), ("R", -1)):
            self.add_bone(f"ear.{label}", (sign * 0.068, -0.545, 0.905), (sign * 0.112, -0.560, 0.830), "head")
            self.add_bone(f"upper_front.{label}", (sign * 0.110, -0.290, 0.560), (sign * 0.122, -0.225, 0.385), "chest")
            self.add_bone(f"lower_front.{label}", (sign * 0.122, -0.225, 0.385), (sign * 0.118, -0.262, 0.105), f"upper_front.{label}")
            self.add_bone(f"paw_front.{label}", (sign * 0.118, -0.262, 0.105), (sign * 0.120, -0.335, 0.025), f"lower_front.{label}")
            self.add_bone(f"thigh.{label}", (sign * 0.090, 0.290, 0.590), (sign * 0.118, 0.205, 0.385), "hips")
            self.add_bone(f"shin.{label}", (sign * 0.118, 0.205, 0.385), (sign * 0.112, 0.390, 0.215), f"thigh.{label}")
            self.add_bone(f"hock.{label}", (sign * 0.112, 0.390, 0.215), (sign * 0.112, 0.365, 0.060), f"shin.{label}")
            self.add_bone(f"paw_hind.{label}", (sign * 0.112, 0.365, 0.060), (sign * 0.114, 0.280, 0.022), f"hock.{label}")


    def limbs(self):
        front = [Limb(f"upper_front.{label}", f"lower_front.{label}", f"paw_front.{label}", (0, 1, 0), True) for label in "LR"]
        return [*front, *(Limb(f"thigh.{label}", f"shin.{label}", f"hock.{label}", (0, -1, 0), True) for label in "LR")]

    def skull(self):
        return self.ellipsoid((0, -0.620, 0.835), (0.070, 0.150, 0.075))


class HoundBody:
    def __init__(self, builder, skeleton):
        self.builder = builder
        self.skeleton = skeleton
        self.m = builder.materials
        self.voxel = 0.0070
        self.body_budget = 21000

    def build(self):
        self.build_body()
        self.build_mouth()
        for label, sign in (("L", 1), ("R", -1)):
            self.build_eye(label, sign)
            self.build_ear(label, sign)
            self.build_claws(label, sign)
        self.build_nose()
        self.build_collar()
        self.build_harness()

    def tube(self, name, path, radii, segments=28):
        return self.builder.add_tube(name, path, radii, self.m["coat"], ["hips"], segments, reference=(1, 0, 0))

    def leg_pieces(self, label, sign):
        def out(points):
            return [(sign * x, y, z) for x, y, z in points]

        front = [(0.085, -0.265, 0.640), (0.108, -0.290, 0.560), (0.120, -0.250, 0.455), (0.122, -0.228, 0.385), (0.121, -0.240, 0.280), (0.118, -0.258, 0.160), (0.118, -0.264, 0.100), (0.119, -0.285, 0.050)]
        front_radii = [(0.085, 0.050), (0.092, 0.058), (0.066, 0.050), (0.052, 0.041), (0.040, 0.034), (0.030, 0.028), (0.032, 0.030), (0.034, 0.032)]
        hind = [(0.070, 0.270, 0.640), (0.094, 0.265, 0.560), (0.112, 0.235, 0.460), (0.118, 0.222, 0.385), (0.115, 0.300, 0.295), (0.112, 0.378, 0.222), (0.112, 0.384, 0.150), (0.112, 0.366, 0.070)]
        hind_radii = [(0.095, 0.055), (0.110, 0.062), (0.092, 0.056), (0.064, 0.046), (0.042, 0.034), (0.031, 0.025), (0.026, 0.025), (0.031, 0.029)]
        pieces = [self.tube(f"FrontLeg.{label}", out(front), front_radii), self.tube(f"HindLeg.{label}", out(hind), hind_radii)]
        for x, y, name in ((0.119, -0.300, "Front"), (0.113, 0.335, "Hind")):
            pieces.append(self.tube(f"{name}Pad.{label}", out([(x, y + 0.045, 0.030), (x, y + 0.010, 0.036), (x, y - 0.030, 0.026)]), [(0.024, 0.030), (0.034, 0.040), (0.022, 0.036)]))
            for index, spread in enumerate((-0.030, -0.011, 0.011, 0.030)):
                ahead = 0.066 if index in (1, 2) else 0.052
                pieces.append(self.tube(f"{name}Toe{index}.{label}", out([(x + spread * 0.7, y + 0.005, 0.034), (x + spread, y - ahead * 0.6, 0.030), (x + spread * 1.06, y - ahead, 0.016)]), [0.0140, 0.0155, 0.0095], 14))
        return pieces

    def build_body(self):
        trunk = [(0, 0.395, 0.610), (0, 0.350, 0.620), (0, 0.250, 0.622), (0, 0.120, 0.600), (0, -0.020, 0.578), (0, -0.160, 0.566), (0, -0.280, 0.580), (0, -0.370, 0.615), (0, -0.410, 0.640)]
        trunk_radii = [(0.035, 0.040), (0.082, 0.090), (0.106, 0.112), (0.102, 0.100), (0.122, 0.138), (0.142, 0.172), (0.138, 0.172), (0.104, 0.126), (0.050, 0.050)]
        neck = [(0, -0.280, 0.620), (0, -0.370, 0.690), (0, -0.440, 0.760), (0, -0.500, 0.825), (0, -0.530, 0.850)]
        skull = [(0, -0.470, 0.840), (0, -0.510, 0.855), (0, -0.560, 0.862), (0, -0.605, 0.858), (0, -0.640, 0.842)]
        muzzle = [(0, -0.590, 0.832), (0, -0.640, 0.828), (0, -0.700, 0.822), (0, -0.750, 0.818), (0, -0.772, 0.816)]
        tail = [(0, 0.350, 0.665), (0, 0.395, 0.652), (0, 0.470, 0.600), (0, 0.545, 0.490), (0, 0.600, 0.390)]
        pieces = [
            self.tube("Trunk", trunk, trunk_radii, 40),
            self.tube("Neck", neck, [(0.130, 0.122), (0.114, 0.108), (0.099, 0.094), (0.086, 0.084), (0.050, 0.050)], 36),
            self.tube("Skull", skull, [(0.040, 0.045), (0.074, 0.090), (0.080, 0.100), (0.066, 0.084), (0.040, 0.050)], 34),
            self.tube("Muzzle", muzzle, [(0.052, 0.060), (0.044, 0.057), (0.039, 0.053), (0.036, 0.048), (0.018, 0.028)], 30),
            self.tube("Tail", tail, [0.034, 0.033, 0.026, 0.020, 0.008], 18),
        ]
        for label, sign in (("L", 1), ("R", -1)):
            pieces += self.leg_pieces(label, sign)
            pieces.append(self.tube(f"Cheek.{label}", [(sign * 0.040, -0.540, 0.815), (sign * 0.052, -0.580, 0.815), (sign * 0.038, -0.625, 0.815)], [(0.030, 0.018), (0.040, 0.026), (0.024, 0.016)], 18))
            pieces.append(self.tube(f"Brow.{label}", [(sign * 0.018, -0.622, 0.884), (sign * 0.036, -0.618, 0.886), (sign * 0.054, -0.598, 0.876)], [0.010, 0.014, 0.010], 14))
            pieces.append(self.tube(f"Flew.{label}", [(sign * 0.026, -0.630, 0.806), (sign * 0.031, -0.690, 0.793), (sign * 0.026, -0.742, 0.793)], [(0.022, 0.012), (0.026, 0.013), (0.018, 0.011)], 16))
        self.sculpt_muscles(self.fuse("Body", pieces))

    def fuse(self, name, pieces):
        bpy.ops.object.select_all(action="DESELECT")
        for piece in pieces:
            piece.select_set(True)
        merged = pieces[0]
        bpy.context.view_layer.objects.active = merged
        self.builder.parts = [part for part in self.builder.parts if part[0] not in pieces]
        bpy.ops.object.join()
        self.builder.apply_modifier(merged, "REMESH", mode="VOXEL", voxel_size=self.voxel)
        self.builder.apply_modifier(merged, "SMOOTH", factor=0.5, iterations=5)
        self.builder.simplify(merged, self.body_budget)
        vertices = [tuple(vertex.co) for vertex in merged.data.vertices]
        faces = [tuple(polygon.vertices) for polygon in merged.data.polygons]
        bpy.data.objects.remove(merged)
        return self.builder.add_mesh(name, vertices, faces, self.m["coat"], self.body_weights)

    def sculpt_muscles(self, body):
        points = np.array([vertex.co for vertex in body.data.vertices])
        normals = np.array([vertex.normal for vertex in body.data.vertices])
        x, y, z = points.T
        side = smoothstep(0.03, 0.08, np.abs(x))
        swell = 0.010 * side * bump(y + 0.275, z - 0.560, 0.045, 0.060) - 0.008 * side * bump(y + 0.175, z - 0.560, 0.016, 0.080)
        swell += 0.010 * side * bump(y - 0.270, z - 0.520, 0.050, 0.060) - 0.008 * side * bump(y - 0.165, z - 0.580, 0.020, 0.070)
        for index in range(6):
            swell -= 0.0030 * side * bump(y - 0.085 + index * 0.040 + 0.18 * (z - 0.56), z - 0.570, 0.0065, 0.060)
        swell += 0.0045 * np.sin((z - 0.55 * y) * 130) * bump(y + 0.420, z - 0.730, 0.045, 0.060)
        swell += 0.0035 * fractal_noise(y * 30 + x * 12, z * 30, 3, 4) * smoothstep(0.20, 0.45, z) * smoothstep(-0.56, -0.48, y)
        for vertex, place in zip(body.data.vertices, points + normals * swell[:, None]):
            vertex.co = place

    def body_weights(self, points):
        x, y, z = points.T
        tail = smoothstep(0.375, 0.420, y) * smoothstep(0.360, 0.385, z)
        hips = smoothstep(0.02, 0.20, y)
        head = smoothstep(-0.475, -0.530, y - 0.35 * (z - 0.83))
        neck = smoothstep(-0.300, -0.400, y - 0.35 * (z - 0.66)) * (1 - head)
        spine = smoothstep(-0.19, 0.0, y) * (1 - hips)
        chest = np.clip(1 - hips - head - neck - spine, 0, 1)
        weights = {"hips": hips, "spine": spine, "chest": chest, "neck": neck, "head": head}
        weights = self.hand_over(weights, points, tail, ["tail1", "tail2", "tail3"])
        for label, sign in (("L", 1), ("R", -1)):
            near = smoothstep(0.015, 0.070, sign * x)
            front = smoothstep(0.590, 0.420, z) * near * smoothstep(-0.02, -0.14, y)
            hind = smoothstep(0.610, 0.440, z) * near * smoothstep(0.08, 0.17, y) * (1 - tail)
            weights = self.hand_over(weights, points, front, [f"{bone}.{label}" for bone in ("upper_front", "lower_front", "paw_front")])
            weights = self.hand_over(weights, points, hind, [f"{bone}.{label}" for bone in ("thigh", "shin", "hock", "paw_hind")])
        return weights

    def hand_over(self, weights, points, amount, bones):
        share = self.skeleton.proximity_weights(points, bones)
        return {name: value * (1 - amount) for name, value in weights.items()} | {name: value * amount for name, value in share.items()}

    def build_mouth(self):
        jaw = [(0, -0.585, 0.790), (0, -0.640, 0.778), (0, -0.700, 0.772), (0, -0.738, 0.774), (0, -0.752, 0.778)]
        self.builder.add_tube("LowerJaw", jaw, [(0.016, 0.036), (0.015, 0.031), (0.013, 0.026), (0.011, 0.021), (0.005, 0.010)], self.m["coat"], ["jaw"], 24, rows=26, reference=(1, 0, 0))
        inside = [(0, -0.600, 0.796), (0, -0.660, 0.787), (0, -0.715, 0.783), (0, -0.742, 0.784)]
        self.builder.add_tube("LowerGums", inside, [(0.006, 0.027), (0.006, 0.024), (0.006, 0.019), (0.003, 0.009)], self.m["gums"], ["jaw"], 18, rows=16, reference=(1, 0, 0))
        self.builder.add_tube("Palate", [(0, -0.600, 0.792), (0, -0.670, 0.790), (0, -0.735, 0.791)], [(0.010, 0.027), (0.010, 0.024), (0.008, 0.017)], self.m["gums"], ["head"], 18, rows=12, reference=(1, 0, 0))
        self.builder.add_tube("Tongue", [(0, -0.620, 0.797), (0, -0.670, 0.793), (0, -0.715, 0.790), (0, -0.738, 0.789)], [(0.005, 0.017), (0.005, 0.018), (0.004, 0.016), (0.002, 0.006)], self.m["tongue"], ["jaw"], 16, rows=14, reference=(1, 0, 0))
        for sign in (1, -1):
            self.fang(f"UpperFang.{sign}", (sign * 0.0205, -0.732, 0.797), (sign * 0.0225, -0.737, 0.766), 0.0055, "head")
            self.fang(f"LowerFang.{sign}", (sign * 0.0150, -0.735, 0.781), (sign * 0.0165, -0.742, 0.806), 0.0048, "jaw")
            for index, along in enumerate(np.linspace(-0.712, -0.640, 5)):
                spread = 0.0215 + 0.05 * (along + 0.712)
                self.fang(f"UpperTooth.{sign}.{index}", (sign * spread, along, 0.794), (sign * spread, along, 0.780), 0.0052, "head")
                self.fang(f"LowerTooth.{sign}.{index}", (sign * (spread - 0.004), along - 0.006, 0.780), (sign * (spread - 0.004), along - 0.006, 0.793), 0.0048, "jaw")
        for index, across in enumerate(np.linspace(-0.012, 0.012, 6)):
            self.fang(f"UpperIncisor.{index}", (across, -0.748, 0.797), (across, -0.750, 0.786), 0.0028, "head")
            self.fang(f"LowerIncisor.{index}", (across * 0.85, -0.746, 0.782), (across * 0.85, -0.748, 0.791), 0.0025, "jaw")

    def fang(self, name, root, tip, radius, bone):
        root, tip = np.array(root), np.array(tip)
        self.builder.add_tube(name, [root, root + (tip - root) * 0.5, tip], [radius, radius * 0.72, radius * 0.10], self.m["teeth"], [bone], 8, rows=5, reference=(1, 0.1, 0))

    def build_eye(self, label, sign):
        outward = np.array([sign * 0.60, -0.79, 0.12])
        outward /= np.linalg.norm(outward)
        centre = self.surface_spot((sign * 0.0360, -0.5900, 0.8640), outward) - outward * 0.0072
        self.ball(f"Eye.{label}", centre, outward, 0.0125, self.m["eye"])
        self.ball(f"Pupil.{label}", centre + outward * 0.0068, outward, 0.0064, self.m["pupil"])
        across = np.cross((0, 0, 1), outward)
        across /= np.linalg.norm(across)
        up = np.cross(outward, across)
        turn = np.linspace(0, 2 * np.pi, 25)
        rim = centre + outward * 0.0058 + 0.0134 * np.cos(turn)[:, None] * across + 0.0084 * np.sin(turn)[:, None] * up
        self.builder.add_tube(f"EyeRim.{label}", rim, [0.0040] * 25, self.m["nose"], ["head"], 10, rows=44, reference=tuple(outward))

    def ball(self, name, centre, axis, radius, material):
        angles = np.linspace(0.05, np.pi - 0.05, 9)
        path = [centre - axis * radius * np.cos(angle) for angle in angles]
        self.builder.add_tube(name, path, [radius * np.sin(angle) for angle in angles], material, ["head"], 18, rows=14, reference=(0.3, 0.2, 1))

    def build_ear(self, label, sign):
        path = [(sign * 0.048, -0.545, 0.912), (sign * 0.072, -0.552, 0.922), (sign * 0.096, -0.566, 0.898), (sign * 0.106, -0.580, 0.860), (sign * 0.104, -0.594, 0.826)]

        def weights(points):
            free = smoothstep(0.062, 0.086, np.abs(points[:, 0]))
            return {"head": 1 - free, f"ear.{label}": free}

        self.builder.add_tube(f"Ear.{label}", path, [(0.012, 0.024), (0.010, 0.036), (0.008, 0.036), (0.0065, 0.026), (0.003, 0.006)], self.m["coat"], weights, 22, rows=24, reference=(0, 1, 0))

    def build_claws(self, label, sign):
        for x, y, bone in ((0.119, -0.300, "paw_front"), (0.113, 0.335, "paw_hind")):
            for index, spread in enumerate((-0.030, -0.011, 0.011, 0.030)):
                ahead = 0.066 if index in (1, 2) else 0.052
                root = np.array([sign * (x + spread * 1.06), y - ahead + 0.002, 0.018])
                self.builder.add_tube(f"Claw.{bone}.{label}.{index}", [root, root + (0, -0.012, -0.002), root + (0, -0.021, -0.013)], [0.0052, 0.0042, 0.0008], self.m["claw"], [f"{bone}.{label}"], 8, rows=6, reference=(1, 0, 0))

    def build_nose(self):
        path = [(0, -0.748, 0.838), (0, -0.766, 0.838), (0, -0.784, 0.832), (0, -0.790, 0.826)]
        self.builder.add_tube("Nose", path, [(0.014, 0.018), (0.016, 0.021), (0.012, 0.016), (0.003, 0.004)], self.m["nose"], ["head"], 22, rows=18, reference=(1, 0, 0))
        for sign in (1, -1):
            self.builder.add_stud(f"Nostril.{sign}", (sign * 0.0090, -0.7845, 0.834), (sign * 0.5, -1, 0.1), 0.0042, self.m["pupil"], ["head"])

    def ring(self, centre, normal, wide, deep, count=49):
        normal = np.array(normal, float) / np.linalg.norm(normal)
        ahead = np.cross((1.0, 0, 0), normal)
        turn = np.linspace(0, 2 * np.pi, count)
        return np.array(centre) + wide * np.cos(turn)[:, None] * np.array([1.0, 0, 0]) + deep * np.sin(turn)[:, None] * ahead

    def build_collar(self):
        centre, along = np.array([0, -0.4350, 0.7540]), np.array([0, -0.70, 0.72])
        along /= np.linalg.norm(along)
        directions = self.ring((0, 0, 0), along, 1.0, 1.0)
        reach = np.array([np.linalg.norm(self.surface_spot(centre, direction) - centre) for direction in directions])
        loop = centre + directions * (reach + 0.0060)[:, None]
        self.builder.add_tube("Collar.Strap", loop, [(0.0200, 0.0050)] * 49, self.m["collar"], ["neck"], 14, rows=90, reference=tuple(along))
        for index in range(0, 48, 4):
            outward, spot = directions[index], loop[index] + directions[index] * 0.0040
            self.builder.add_tube(f"Collar.Spike{index}", [spot - outward * 0.002, spot + outward * 0.012, spot + outward * 0.032], [0.0085, 0.0070, 0.0006], self.m["iron"], ["neck"], 10, rows=6, reference=tuple(along))
        low = loop[np.argmin(loop[:, 2] + loop[:, 1])]
        for index in range(5):
            middle = low + np.array([0, -0.006, -0.020 - 0.021 * index])
            turn = np.linspace(0, 2 * np.pi, 17)
            wide = np.array([1.0, 0, 0]) if index % 2 else np.array([0, 1.0, 0])
            link = middle + 0.0085 * np.cos(turn)[:, None] * wide + 0.0145 * np.sin(turn)[:, None] * np.array([0, 0, 1.0])
            self.builder.add_tube(f"Collar.Link{index}", link, [0.0031] * 17, self.m["iron"], ["neck"], 8, rows=24, reference=(0.6, 0.6, 0.1))

    def build_harness(self):
        leather, iron = self.m["collar"], self.m["iron"]
        self.strap("Harness.Girth", (0, -0.135, 0.5680), (0, -1, 0.06), ["chest", "spine"])
        self.strap("Harness.Breast", (0, -0.3400, 0.6300), (0, -0.90, 0.36), ["chest", "neck"])
        up = np.array([0, 0, 1.0])
        back = [self.surface_spot((0, along, 0.60), up) + up * 0.0040 for along in (-0.130, -0.190, -0.250, -0.300)]
        self.builder.add_tube("Harness.Back", back, [(0.0050, 0.0210)] * 4, leather, ["chest"], 14, rows=16, reference=(1, 0, 0))
        for side in (1, -1):
            plate = [(-0.050, -0.036), (0.046, -0.044), (0.056, 0.004), (0.036, 0.046), (-0.044, 0.040)]
            outward = np.array([side * 0.94, 0.0, 0.34])
            spot = self.surface_spot((0, -0.2350, 0.5750), outward) + outward * 0.0060
            self.builder.add_plate(f"Harness.Plate{side}", plate, 0.0050, spot, outward, (0, 0, 1), iron, ["chest"], bevel=0.003)

    def surface_spot(self, centre, direction):
        body = next(obj for obj, _ in self.builder.parts if obj.name == "Body")
        bpy.context.view_layer.update()
        hit, place, _, _ = body.ray_cast(tuple(np.array(centre) + direction * 0.4), tuple(-direction))
        if not hit:
            raise ValueError(f"No body surface outwards from {centre}")
        return np.array(place)

    def strap(self, name, centre, normal, bones):
        directions = self.ring((0, 0, 0), normal, 1.0, 1.0)
        reach = np.array([np.linalg.norm(self.surface_spot(centre, direction) - centre) for direction in directions])
        reach = np.maximum(reach, (np.roll(reach[:-1], 1)[np.arange(49) % 48] + np.roll(reach[:-1], -1)[np.arange(49) % 48]) / 2)
        loop = np.array(centre) + directions * (reach + 0.0055)[:, None]
        along = np.array(normal, float) / np.linalg.norm(normal)
        self.builder.add_tube(name, loop, [(0.0180, 0.0045)] * 49, self.m["collar"], bones, 14, rows=96, reference=tuple(along))
        for index in range(0, 48, 6):
            self.builder.add_stud(f"{name}.Stud{index}", loop[index] + directions[index] * 0.0035, directions[index], 0.0080, self.m["iron"], bones)
