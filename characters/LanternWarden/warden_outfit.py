import numpy as np
from mathutils import Vector

from AldrenVey.build_aldren import AldrenOutfit
from common.modelling.outfit import Outfit
from common.modelling.sculpting import monotone_curve, smoothstep, superellipse
from LanternWarden.lantern import BeltLantern


class WardenOutfit(AldrenOutfit):
    def __init__(self, builder, weapon, shoulder_shift):
        super().__init__(builder, weapon)
        self.arm_shift = shoulder_shift
        self.leg_bulk = 1.02
        self.hand_material = "gauntlet"
        self.cape_heights = [1.545, 1.532, 1.508, 1.478, 1.430, 1.370, 1.260, 1.120, 0.940, 0.690, 0.400]
        self.vambraces, self.greaves, self.cuisses = {}, {}, {}

    def torso_shape(self, theta, z, inflate=0.0):
        keys = [0.90, 0.98, 1.06, 1.14, 1.22, 1.32, 1.40, 1.46, 1.505, 1.535, 1.560]
        width = monotone_curve(keys, [0.168, 0.174, 0.164, 0.158, 0.168, 0.190, 0.200, 0.192, 0.158, 0.104, 0.074], z) + inflate
        front = monotone_curve(keys, [0.108, 0.114, 0.112, 0.112, 0.122, 0.138, 0.142, 0.128, 0.098, 0.070, 0.058], z) + inflate
        back = monotone_curve(keys, [0.116, 0.122, 0.106, 0.098, 0.106, 0.122, 0.128, 0.124, 0.110, 0.094, 0.080], z) + inflate
        return superellipse(theta, width, front, back, 2.45)

    def torso_point(self, theta, z, lift=0.0):
        x, forward = self.torso_shape(theta, z, 0.004 + lift)
        return np.stack([x, -forward, np.broadcast_to(z, x.shape)], -1)

    def plate_point(self, theta, z, lift=0.0):
        points = self.torso_point(theta, z, 0.011 + lift)
        keel = 0.013 * np.exp(-((points[..., 0] / 0.045) ** 2)) * smoothstep(1.09, 1.24, z) * smoothstep(1.49, 1.42, z)
        points[..., 1] -= keel * smoothstep(0.1, 0.5, np.cos(theta))
        return points

    def build(self):
        self.build_mail()
        self.build_cuirass()
        self.build_gorget()
        self.build_faulds()
        self.build_tabards()
        self.build_tassets()
        self.build_belts()
        self.build_cape()
        for side, label in ((1, "L"), (-1, "R")):
            self.build_arm(side, label)
            self.build_plate_hand(side, label)
            self.build_leg(side, label)
            self.build_leg_plates(side, label)
        self.build_hangers()
        self.build_belt_lantern()

    def skirt_point(self, theta, fall, lift, pleat):
        spread = np.clip(fall / 0.30, 0, None) ** 0.8
        x, forward = superellipse(theta, 0.174 + lift + 0.050 * spread, 0.116 + lift + 0.052 * spread, 0.124 + lift + 0.046 * spread, 2.4)
        wave = 1 + pleat * np.minimum(spread, 1.3) * np.sin(theta * 12 + 0.6 * np.sin(theta * 3))
        return np.stack([x * wave, -forward * wave, 1.020 - fall], -1)

    def add_edge(self, name, path, bones, radius=0.0040, rows=120):
        self.builder.add_tube(name, path, [radius] * len(path), self.m["brass"], bones, 8, rows=rows, reference=(0.03, 0.02, 1))

    def build_mail(self):
        theta, z = np.meshgrid(np.linspace(-np.pi, np.pi, 65), np.linspace(0.985, 1.560, 30))
        self.builder.recalculate(self.builder.add_grid("MailShirt", self.torso_point(theta, z), self.m["mail"], self.torso_bones, np.stack([theta / np.pi * 7, z * 13], -1)))
        theta, part = np.meshgrid(np.linspace(-np.pi, np.pi, 81), np.linspace(0, 1, 11))
        points = self.skirt_point(theta, part * 0.330, 0.0, 0.012)
        self.finish_cloth(self.builder.add_grid("MailSkirt", points, self.m["mail"], self.skirt_weights, np.stack([theta / np.pi * 7, points[..., 2] * 13], -1)), 0.004)

    def build_cuirass(self):
        for name, middle, reach, low, high, dip in (("BreastPlate", 0.0, 1.40, 1.085, 1.490, 0.050), ("BackPlate", np.pi, 1.40, 1.085, 1.500, 0.024)):
            across, rise = np.meshgrid(np.linspace(-1, 1, 65), np.linspace(0, 1, 40))
            top = high - dip * np.exp(-((across / 0.34) ** 2)) - 0.090 * smoothstep(0.62, 1.0, np.abs(across))
            bottom = low - 0.030 * np.exp(-((across / 0.35) ** 2))
            z = bottom + (top - bottom) * rise
            theta = middle + across * reach * (1 - 0.16 * smoothstep(0.70, 1.0, rise))
            flute = 0.0022 * np.exp(-0.5 * (((np.abs(across) - 0.30 - 0.12 * rise) / 0.018) ** 2)) * smoothstep(0.0, 0.1, rise) * smoothstep(1.0, 0.9, rise)
            points = self.plate_point(theta, z, flute)
            self.finish_cloth(self.builder.add_grid(name, points, self.m["plate"], self.torso_bones, np.stack([theta / np.pi * 3, z * 5], -1)), 0.006)
            border = np.concatenate([points[::3, 0], points[-1, ::4], points[::-3, -1], points[0, ::-4]])
            self.add_edge(f"{name}Edge", border, self.torso_bones, 0.0042, 210)
        strap = [(-0.044, -0.011), (0.044, -0.011), (0.044, 0.011), (-0.044, 0.011)]
        for angle in (1.50, -1.50):
            for height in (1.150, 1.250):
                spot, normal = self.torso_point(np.array(angle), np.array(height), 0.016), self.normal_at(self.torso_point, angle, height)
                self.builder.add_plate(f"PlateStrap.{angle}.{height}", strap, 0.006, spot, normal, (0, 0, 1), self.m["strap"], self.torso_bones)
                self.builder.add_stud(f"PlateStud.{angle}.{height}", spot + normal * 0.004, normal, 0.0065, self.m["brass"], self.torso_bones)

    def build_gorget(self):
        theta, rise = np.meshgrid(np.linspace(-np.pi, np.pi, 65), np.linspace(0, 1, 12))
        roll = 0.005 * smoothstep(0.80, 1.0, rise)
        x, forward = superellipse(theta, 0.166 - 0.078 * rise**0.62 + roll, 0.116 - 0.040 * rise**0.62 + roll, 0.130 - 0.036 * rise**0.62 + roll, 2.15)
        points = np.stack([x, 0.002 - forward, 1.494 + rise * (0.066 + 0.018 * (1 - np.cos(theta)) / 2)], -1)
        obj = self.builder.add_grid("Gorget", points, self.m["plate"], ["chest"], np.stack([theta, rise * 0.6], -1))
        self.builder.recalculate(obj)
        self.face_outward(obj)
        self.builder.apply_modifier(obj, "SOLIDIFY", thickness=0.005, offset=-1)
        self.add_edge("GorgetRim", points[-1][::2], ["chest"], 0.0044)

    def build_faulds(self):
        for layer in range(3):
            theta, part = np.meshgrid(np.linspace(-np.pi, np.pi, 81), np.linspace(0, 1, 6))
            fall = 0.006 + layer * 0.040 + part * 0.050
            points = self.skirt_point(theta, fall, 0.013 + 0.004 * part - 0.001 * layer, 0.0)
            self.finish_cloth(self.builder.add_grid(f"Fauld.{layer}", points, self.m["plate"], self.skirt_weights, np.stack([theta / np.pi * 3, part * 0.3], -1)), 0.005)
            rim = self.skirt_point(np.linspace(-np.pi, np.pi, 65), np.full(65, 0.056 + layer * 0.040), 0.0165 - 0.001 * layer, 0.0)
            self.add_edge(f"FauldEdge.{layer}", rim, self.skirt_weights, 0.0030, 130)

    def build_tabards(self):
        for name, centre, width, length in (("TabardFront", 0.0, 0.60, 0.500), ("TabardBack", np.pi, 0.64, 0.500)):
            across, fall = np.meshgrid(np.linspace(-1, 1, 33), np.linspace(0, 1, 26))
            theta = centre + across * width
            points = self.skirt_point(theta, 0.004 + fall * length * (1 + 0.10 * (1 - np.abs(across))), 0.024, 0.010)
            self.finish_cloth(self.builder.add_grid(name, points, self.m["tabard"], self.skirt_weights, np.stack([theta * 2.2, points[..., 2] * 13], -1)), 0.0035)
            border = np.concatenate([points[:, 0], points[-1, 1:-1], points[::-1, -1]])
            self.add_edge(f"{name}Hem", border, self.skirt_weights, 0.0034, 150)
        self.build_lantern_badge()

    def skirt_weights(self, points):
        legs = 0.88 * smoothstep(1.0, 0.80, points[:, 2])
        left = smoothstep(-0.20, 0.20, points[:, 0])
        return {"hips": 1 - legs, "thigh.L": legs * left, "thigh.R": legs * (1 - left)}

    def build_lantern_badge(self):
        size = 512
        mask = self.lantern_mask(size)
        pixels = np.concatenate([np.broadcast_to(np.array([0.82, 0.68, 0.40]), (size, size, 3)), mask[..., None]], -1)
        material = self.m.make("WardenBadge", (1, 1, 1), 0.5, colour_map=self.m.save_image("warden_badge", pixels), alpha=True)
        u, v = np.meshgrid(np.linspace(0, 1, 13), np.linspace(0, 1, 17))
        points = self.skirt_point((u - 0.5) * 0.92, 0.350 - 0.200 * v, 0.0265, 0.010)
        obj = self.builder.add_grid("WardenBadge", points, material, self.skirt_weights, np.stack([u, v], -1))
        if sum((p.normal * p.area for p in obj.data.polygons), Vector()).y > 0:
            obj.data.flip_normals()

    def build_tassets(self):
        for side, label in ((1, "L"), (-1, "R")):
            across, part = np.meshgrid(np.linspace(-1, 1, 17), np.linspace(0, 1, 16))
            theta = side * (1.00 + 0.36 * across * (1 - 0.15 * part))
            points = self.skirt_point(theta, 0.112 + 0.190 * part * (1 - 0.16 * across**2), 0.018 + 0.005 * np.cos(across * 1.5), 0.0)
            self.finish_cloth(self.builder.add_grid(f"Tasset.{label}", points, self.m["plate"], self.skirt_weights, np.stack([theta, points[..., 2] * 5], -1)), 0.005)
            border = np.concatenate([points[::2, 0], points[-1, ::2], points[::-2, -1], points[0, ::-2]])
            self.add_edge(f"TassetEdge.{label}", border, self.skirt_weights, 0.0036, 90)

    def build_belts(self):
        self.add_belt("Belt", 1.045, 0.021, 0.018)
        self.add_buckle("main", 0.0, 1.045, 0.020, 0.034)

    def sleeve_path(self, side):
        path = self.arm_path(side)
        joint = np.array([side * (0.19 + self.arm_shift), 0.010, 1.485])
        dome = [joint + np.array([side * lean, 0, rise]) for lean, rise in ((-0.010, 0.030), (-0.007, 0.025), (-0.003, 0.012))]
        return np.concatenate([dome, path[1:]])

    def build_arm(self, side, label):
        bones = self.arm_sets[label]
        radii = [(0.0008, 0.0008), (0.030, 0.034), (0.050, 0.056), (0.064, 0.070), (0.062, 0.066), (0.054, 0.057), (0.048, 0.051), (0.042, 0.044)]
        self.builder.add_tube(f"MailSleeve.{label}", self.sleeve_path(side), radii, self.m["mail"], bones, 36, rows=64)
        shift = np.array([side * self.arm_shift, 0, 0])
        upper = np.array([(side * 0.222, 0.016, 1.395), (side * 0.240, 0.020, 1.330), (side * 0.258, 0.022, 1.275)]) + shift
        self.builder.add_tube(f"Rerebrace.{label}", upper, [(0.0680, 0.0735), (0.0670, 0.0715), (0.0620, 0.0660)], self.m["plate"], [f"upper_arm.{label}"], 36, rows=10)
        cuff = np.array([(side * 0.291, 0.012, 1.155), (side * 0.311, -0.005, 1.065), (side * 0.332, -0.026, 0.975)]) + shift
        sizes = [(0.0620, 0.0650), (0.0565, 0.0590), (0.0470, 0.0490)]
        self.vambraces[label] = (cuff, sizes)
        self.builder.add_tube(f"Vambrace.{label}", cuff, sizes, self.m["plate"], [f"forearm.{label}"], 40, rows=14)
        for index, t in enumerate((0.02, 0.98)):
            centre, reach = cuff[0] + (cuff[2] - cuff[0]) * t, (cuff[2] - cuff[0]) * 0.025
            size = (0.0640 - 0.0150 * t, 0.0670 - 0.0160 * t)
            self.builder.add_tube(f"VambraceBand.{label}.{index}", [centre - reach, centre + reach], [size] * 2, self.m["brass"], [f"forearm.{label}"], 40, rows=4)
        self.build_elbow(side, label, shift)
        self.build_spaulder(side, label)

    def build_elbow(self, side, label, shift):
        bones = [f"upper_arm.{label}", f"forearm.{label}"]
        corners = np.radians(np.arange(8) * 45 + 22.5)
        octagon = np.stack([np.cos(corners), np.sin(corners)], 1)
        spot = np.array([side * 0.332, 0.034, 1.214]) + shift
        normal = (side, 0.35, 0.0)
        self.builder.add_plate(f"Couter.{label}", octagon * 0.047, 0.013, spot, normal, (0, 0, 1), self.m["plate"], bones, bevel=0.006)
        self.builder.add_stud(f"CouterBoss.{label}", spot + np.array([side * 0.007, 0.002, 0]), normal, 0.0200, self.m["brass"], bones)
        point = np.array([side * 0.276, 0.072, 1.214]) + shift
        self.builder.add_stud(f"ElbowCop.{label}", point, (side * 0.25, 1, 0), 0.0440, self.m["plate"], bones)

    def build_spaulder(self, side, label):
        bones = [f"clavicle.{label}", f"upper_arm.{label}"]
        for layer in range(4):
            spread, tilt = np.meshgrid(np.linspace(-1, 1, 27), np.linspace(0, 1, 10))
            centre = np.array([side * (0.194 + layer * 0.014), 0.012, 1.446 - layer * 0.030])
            radius = 0.098 - layer * 0.0035
            start, end = 1.95 - layer * 0.40, 0.58 - layer * 0.24
            lift, phi = start + (end - start) * tilt, spread * (1.28 + 0.06 * layer)
            x = centre[0] + side * radius * np.cos(lift) * np.cos(phi)
            y = centre[1] + radius * 1.12 * np.sin(phi) * (0.75 + 0.25 * np.cos(lift))
            z = centre[2] + radius * np.sin(lift) * (0.72 + 0.28 * np.cos(phi)) - 0.006 * np.abs(spread) ** 3
            points = np.stack([x, y, z], -1)
            obj = self.builder.add_grid(f"Spaulder.{label}.{layer}", points, self.m["plate"], bones)
            if sum(p.normal.dot(p.center - Vector(centre)) * p.area for p in obj.data.polygons) < 0:
                obj.data.flip_normals()
            self.builder.apply_modifier(obj, "SOLIDIFY", thickness=0.005, offset=1)
            rim = points[-1][::2]
            self.builder.add_tube(f"SpaulderEdge.{label}.{layer}", rim, [0.0038] * len(rim), self.m["brass"], bones, 8, rows=34, reference=(0, 0, 1))

    def build_knuckles(self, side, bone, places):
        for index, y in enumerate(places):
            self.builder.add_stud(f"Knuckle.{bone[-1]}.{index}", (side * (0.3555 + self.arm_shift), y, 0.876), (side, 0, 0.2), 0.0080, self.m["plate"], [bone])

    def build_plate_hand(self, side, label):
        Outfit.build_hand(self, side, label)
        shift = np.array([side * self.arm_shift, 0, 0])
        u, v = np.meshgrid(np.linspace(-1, 1, 11), np.linspace(0, 1, 9))
        y = -0.042 + 0.012 * (1 - v) + u * (0.036 + 0.006 * v)
        x = side * (0.3555 + 0.004 * np.sin(np.pi * v) - 0.009 * u**2 - 0.006 * (1 - v))
        back = np.stack([x, y, 0.955 - 0.066 * v], -1) + shift
        obj = self.builder.add_grid(f"HandPlate.{label}", back, self.m["plate"], [f"hand.{label}"])
        if sum((p.normal * p.area for p in obj.data.polygons), Vector()).x * side < 0:
            obj.data.flip_normals()
        self.builder.apply_modifier(obj, "SOLIDIFY", thickness=0.004, offset=1)

    def build_leg_plates(self, side, label):
        shin, thigh, knee = [f"shin.{label}"], [f"thigh.{label}"], [f"thigh.{label}", f"shin.{label}"]
        cuisse = np.array([(side * 0.100, -0.003, 0.760), (side * 0.107, -0.005, 0.660), (side * 0.113, -0.006, 0.575)])
        sizes = [(0.0910, 0.0980), (0.0830, 0.0880), (0.0720, 0.0770)]
        self.cuisses[label] = (cuisse, sizes)
        self.builder.add_tube(f"Cuisse.{label}", cuisse, sizes, self.m["plate"], thigh, 36, rows=14)
        greave = np.array([(side * 0.1170, -0.002, 0.440), (side * 0.1210, 0.010, 0.360), (side * 0.1260, 0.019, 0.250), (side * 0.1300, 0.023, 0.135)])
        shape = [(0.0760, 0.0810), (0.0745, 0.0805), (0.0650, 0.0695), (0.0560, 0.0620)]
        self.greaves[label] = (greave, shape)
        self.builder.add_tube(f"Greave.{label}", greave, shape, self.m["plate"], shin, 36, rows=18)
        for index, (height, y, wide, deep) in enumerate(((0.434, -0.001, 0.0785, 0.0835), (0.141, 0.023, 0.0585, 0.0645))):
            x = side * float(np.interp(height, [0.14, 0.45], [0.130, 0.117]))
            self.builder.add_tube(f"GreaveBand.{label}.{index}", [(x, y, height - 0.006), (x, y, height + 0.006)], [(wide, deep)] * 2, self.m["brass"], shin, 36, rows=4)
        corners = np.radians(np.arange(8) * 45 + 22.5)
        octagon = np.stack([np.cos(corners), np.sin(corners)], 1)
        cap = np.array([side * 0.116, -0.082, 0.510])
        self.builder.add_plate(f"KneePlate.{label}", octagon * 0.058, 0.018, cap, (0, -1, 0.08), (0, 0, 1), self.m["plate"], knee, bevel=0.008)
        self.builder.add_stud(f"KneeBoss.{label}", cap + (0, -0.009, 0), (0, -1, 0.08), 0.0240, self.m["brass"], knee)

    def build_boot_straps(self, side, label, boot_bones):
        toe = [(side * 0.1370, -0.060, 0.050), (side * 0.1430, -0.125, 0.042), (side * 0.1480, -0.178, 0.033), (side * 0.1505, -0.208, 0.026)]
        self.builder.add_tube(f"Sabaton.{label}", toe, [(0.0520, 0.0480), (0.0555, 0.0385), (0.0460, 0.0300), (0.0160, 0.0140)], self.m["plate"], [f"foot.{label}"], 24, rows=14, reference=(0, 0, 1))

    def lantern_weights(self, points):
        share = 0.55 * smoothstep(1.0, 0.92, points[:, 2])
        return {"hips": 1 - share, "thigh.R": share}

    def build_belt_lantern(self):
        angle = -1.36
        hook = self.torso_point(np.array(angle), np.array(1.035), 0.060)
        belt = self.torso_point(np.array(angle), np.array(1.045), 0.016)
        self.builder.add_tube("LanternHook", [belt, (belt + hook) / 2 + (0, 0, 0.010), hook], [0.0050, 0.0050, 0.0040], self.m["brass"], ["hips"], 8, rows=10)
        BeltLantern(self.builder, hook, self.lantern_weights).build()
