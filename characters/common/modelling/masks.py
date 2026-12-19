import numpy as np

from common.modelling.head import CHIN_HEIGHT, EYE_X, EYE_Z
from common.modelling.sculpting import MaterialLibrary, monotone_curve


class MaskMaterials(MaterialLibrary):
    def define(self):
        return super().define() | {
            "sun_gold": self.make("SunGold", (0.700, 0.440, 0.120), 0.26, metallic=0.95),
            "raven_black": self.make("RavenLacquer", (0.018, 0.017, 0.022), 0.20),
            "cat_ivory": self.make("CatIvory", (0.660, 0.610, 0.500), 0.42),
            "moon_pearl": self.make("MoonPearl", (0.520, 0.540, 0.580), 0.30, metallic=0.35),
            "mask_red": self.make("MaskRed", (0.330, 0.020, 0.026), 0.30),
        }


class Masked:
    def build(self):
        super().build()
        self.ribbon_lift = 0.0150
        self.build_sun()
        self.build_raven()
        self.build_cat()
        self.build_moon()

    def lifted(self, theta, z, lift):
        x, forward = self.surface(theta, z)
        scale = 1 + lift / np.maximum(np.hypot(x, forward), 0.02)
        return self.to_world(x * scale, forward * scale, z)

    def outward(self, theta, z):
        inner, outer = (self.lifted(np.array([theta]), np.array([z]), lift)[0] for lift in (0.0, 0.01))
        return (outer - inner) / 0.01

    def mask_name(self, kind, part):
        return f"Mask.{kind}.{self.variant}.{part}"

    def build_plate(self, kind, material, rim, span, low_edge, high_edge, lift):
        builder = self.builder
        across, rise = np.meshgrid(np.linspace(-1, 1, 101), np.linspace(0, 1, 45))
        turn = np.abs(across) * span
        low, high = (monotone_curve(*edge, turn) for edge in (low_edge, high_edge))
        points = self.lifted(np.radians(across * span), low + (high - low) * rise, lift)
        eye = self.to_world(np.array([EYE_X]), np.array([0.08]), np.array([EYE_Z]))[0]
        aside, height = np.abs(points[..., 0]) - eye[0], points[..., 2] - eye[2]
        size = max(1.0, 0.80 * self.eye_size)
        hole = np.hypot(aside / (0.0180 * size), (height - aside * 0.20) / (0.0100 * size))
        plate = builder.add_grid(self.mask_name(kind, "Plate"), points, material, ["head"])
        builder.keep_vertices(plate, (hole > 1.0).ravel())
        builder.recalculate(plate)
        if sum(polygon.normal.y * polygon.area for polygon in plate.data.polygons) > 0:
            plate.data.flip_normals()
        builder.simplify(plate, 2400)
        builder.apply_modifier(plate, "SOLIDIFY", thickness=0.0022, offset=-1)
        outline = np.concatenate([points[0, ::2], points[::2, -1], points[-1, ::-2], points[::-2, 0]])
        builder.add_tube(self.mask_name(kind, "Edge"), outline, [0.0021] * len(outline), rim, ["head"], 8, rows=130, reference=(0.3, 1, 0.1))
        self.build_eye_rims(kind, rim, points, eye, size)
        self.build_ribbon(kind, rim, span, (low_edge[1][-1] + high_edge[1][-1]) / 2)

    def build_eye_rims(self, kind, rim, points, eye, size):
        middle = points.shape[1] // 2
        angles = np.linspace(0, 2 * np.pi, 33)
        for half in (points[:, :middle], points[:, middle:]):
            flat = half.reshape(-1, 3)
            side = np.sign(flat[:, 0].sum())
            x = side * (eye[0] + 0.0184 * size * np.cos(angles))
            z = eye[2] + 0.0104 * size * np.sin(angles) + 0.20 * 0.0184 * size * np.cos(angles)
            near = np.argmin(np.hypot(flat[:, None, 0] - x, flat[:, None, 2] - z), axis=0)
            ring = np.stack([x, flat[near, 1] - 0.0006, z], -1)
            self.builder.add_tube(self.mask_name(kind, f"Eye{side > 0}"), ring, [0.0017] * 33, rim, ["head"], 8, rows=44, reference=(0.3, 1, 0.1))

    def build_ribbon(self, kind, material, span, level):
        turn, rise = np.meshgrid(np.linspace(span - 2, 362 - span, 60), np.linspace(-1, 1, 3))
        arch = np.sin(np.radians((turn - span + 2) / (364 - 2 * span) * 180)).clip(0) ** 0.35
        strip = self.lifted(np.radians(np.where(turn > 180, turn - 360, turn)), level + 0.0050 * rise, 0.004 + self.ribbon_lift * arch)
        strap = self.builder.add_grid(self.mask_name(kind, "Ribbon"), strip, material, ["head"])
        self.builder.apply_modifier(strap, "SOLIDIFY", thickness=0.0016, offset=0)

    def build_sun(self):
        gold, red = self.builder.materials["sun_gold"], self.builder.materials["mask_red"]
        low = ([0, 9, 18, 34, 56, 72], [0.0760, 0.0775, 0.0930, 0.0940, 0.1010, 0.1200])
        high = ([0, 20, 45, 72], [0.1560, 0.1560, 0.1520, 0.1400])
        self.build_plate("sun", gold, red, 72, low, high, 0.0062)
        for index, angle in enumerate(np.linspace(-64, 64, 13)):
            level = float(monotone_curve(*high, abs(angle)))
            root = self.lifted(np.array([np.radians(angle)]), np.array([level - 0.004]), 0.0075)[0]
            normal = self.outward(np.radians(angle), level)
            lean = np.radians(angle * 0.95)
            length = 0.036 if index % 2 else 0.052
            ray = [(-0.0085, 0.0), (0.0085, 0.0), (0.0030, length * 0.55), (0.0, length), (-0.0030, length * 0.55)]
            self.builder.add_plate(self.mask_name("sun", f"Ray{index}"), ray, 0.0030, root, normal, (np.sin(lean), 0, np.cos(lean)), gold, ["head"], bevel=0.0008)
        spot = self.lifted(np.array([0.0]), np.array([0.1440]), 0.0080)[0]
        self.builder.add_stud(self.mask_name("sun", "Gem"), spot, self.outward(0.0, 0.1440), 0.0075, red, ["head"])

    def build_raven(self):
        black, gold = self.builder.materials["raven_black"], self.builder.materials["sun_gold"]
        low = ([0, 12, 26, 44, 70], [0.0800, 0.0790, 0.0820, 0.0960, 0.1220])
        high = ([0, 14, 34, 54, 70], [0.1460, 0.1500, 0.1620, 0.1660, 0.1420])
        self.build_plate("raven", black, gold, 70, low, high, 0.0064)
        bridge = self.lifted(np.array([0.0]), np.array([0.0980]), -0.0060)[0]
        path = [bridge, bridge + (0, -0.030, 0.000), bridge + (0, -0.066, -0.008), bridge + (0, -0.102, -0.027), bridge + (0, -0.126, -0.054)]
        radii = [(0.0190, 0.0235), (0.0185, 0.0215), (0.0135, 0.0160), (0.0075, 0.0095), (0.0010, 0.0012)]
        self.builder.add_tube(self.mask_name("raven", "Beak"), path, radii, black, ["head"], 22, lambda t, a: -0.0022 * np.abs(np.sin(a)) ** 8 * (1 - t), rows=26, reference=(0, 0, 1))
        for side in (1, -1):
            nostril = bridge + np.array([side * 0.0172, -0.036, 0.004])
            self.builder.add_stud(self.mask_name("raven", f"Nostril{side}"), nostril, (side, 0, 0.3), 0.0034, gold, ["head"])
            for index, angle in enumerate((40, 50, 60)):
                root = self.lifted(np.array([np.radians(side * angle)]), np.array([0.1560]), 0.0080)[0]
                feather = [(-0.0060, 0.0), (0.0060, 0.0), (0.0072, 0.024), (0.0, 0.052 - index * 0.006), (-0.0072, 0.024)]
                self.builder.add_plate(self.mask_name("raven", f"Feather{side}{index}"), feather, 0.0020, root, self.outward(np.radians(side * angle), 0.156), (side * 0.75, 0.55, 0.8), black, ["head"], bevel=0.0006)

    def build_cat(self):
        ivory, gold = self.builder.materials["cat_ivory"], self.builder.materials["sun_gold"]
        low = ([0, 10, 24, 42, 66], [0.0700, 0.0690, 0.0790, 0.0930, 0.1180])
        high = ([0, 14, 34, 50, 66], [0.1480, 0.1520, 0.1660, 0.1620, 0.1380])
        self.build_plate("cat", ivory, gold, 66, low, high, 0.0062)
        for side in (1, -1):
            turn = np.radians(side * 34)
            root = self.lifted(np.array([turn]), np.array([0.1580]), 0.0050)[0]
            tip = root + np.array([side * 0.012, 0.004, 0.058])
            ear = [root - (0, 0, 0.006), root + (tip - root) * 0.35, root + (tip - root) * 0.75, tip]
            self.builder.add_tube(self.mask_name("cat", f"Ear{side}"), ear, [(0.0210, 0.0055), (0.0165, 0.0050), (0.0070, 0.0035), (0.0010, 0.0010)], ivory, ["head"], 16, rows=14, reference=(0, 1, 0.2))
            lining = [point + (0, -0.0042, 0) for point in (root + (tip - root) * 0.08, root + (tip - root) * 0.4, root + (tip - root) * 0.72)]
            self.builder.add_tube(self.mask_name("cat", f"EarLining{side}"), lining, [(0.0120, 0.0030), (0.0085, 0.0026), (0.0015, 0.0012)], self.builder.materials["mask_red"], ["head"], 12, rows=10, reference=(0, 1, 0.2))
            for index, level in enumerate((0.0790, 0.0850)):
                start = self.lifted(np.array([np.radians(side * 22)]), np.array([level + 0.002]), 0.0075)[0]
                whisker = [start, start + (side * 0.030, -0.012, 0.004 + index * 0.004), start + (side * 0.062, -0.008, index * 0.012 - 0.002)]
                self.builder.add_tube(self.mask_name("cat", f"Whisker{side}{index}"), whisker, [0.0011, 0.0009, 0.0004], gold, ["head"], 6, rows=10)
        nose = self.lifted(np.array([0.0]), np.array([0.0800]), 0.0062)[0]
        self.builder.add_stud(self.mask_name("cat", "Nose"), nose, (0, -1, 0.1), 0.0085, self.builder.materials["mask_red"], ["head"])

    def build_moon(self):
        pearl, gold = self.builder.materials["moon_pearl"], self.builder.materials["sun_gold"]
        low = ([0, 22, 44, 70], [0.0060, 0.0100, 0.0320, 0.0800])
        high = ([0, 30, 52, 70], [0.1680, 0.1640, 0.1560, 0.1440])
        self.build_plate("moon", pearl, gold, 70, low, high, 0.0095)
        turn = np.linspace(-0.80 * np.pi, 0.80 * np.pi, 25)
        outer = np.stack([np.sin(turn) * 0.0230, -np.cos(turn) * 0.0230], -1)
        inner = np.stack([np.sin(turn[::-1]) * 0.0175, 0.0062 - np.cos(turn[::-1]) * 0.0175], -1)
        spot = self.lifted(np.array([0.0]), np.array([0.1640]), 0.0150)[0]
        self.builder.add_plate(self.mask_name("moon", "Crescent"), np.concatenate([outer, inner[1:-1]]), 0.0036, spot, self.outward(0.0, 0.1600), (0, 0, 1), gold, ["head"], bevel=0.0006)
        lips = np.linspace(-0.020, 0.020, 15)
        for name, level, curve in (("Upper", 0.0510, 0.0018), ("Lower", 0.0440, -0.0030)):
            theta = lips / 0.088
            path = self.lifted(theta, level + curve * (1 - (lips / 0.020) ** 2), 0.0098)
            self.builder.add_tube(self.mask_name("moon", f"Lip{name}"), path, [(0.0032 * (1.02 - (x / 0.020) ** 2) ** 0.5, 0.0030) for x in lips], gold, ["head"], 10, rows=26, reference=(0, 0, 1))
        for index, (angle, level) in enumerate(((30, 0.0930), (29, 0.0830), (28, 0.0740))):
            tear = self.lifted(np.array([np.radians(angle)]), np.array([level]), 0.0098)[0]
            self.builder.add_stud(self.mask_name("moon", f"Tear{index}"), tear, self.outward(np.radians(angle), level), 0.0034 - index * 0.0005, gold, ["head"])
