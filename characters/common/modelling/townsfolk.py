import numpy as np
from mathutils import Matrix

from common.modelling.character import HumanoidBuilder
from common.modelling.crowdplay import crowd_motions
from common.modelling.fallplay import unarmed_deaths
from common.modelling.head import VariedHead
from common.modelling.sculpting import MaterialLibrary, fractal_noise, monotone_curve, smoothstep, superellipse, value_noise
from common.modelling.skeleton import HumanoidSkeleton
from Fisherwoman.build_fisherwoman import FisherOutfit

FOLK_SKIN = np.array([0.700, 0.525, 0.430])
DYE_READY = (0.780, 0.765, 0.735)


def unit(vector):
    vector = np.asarray(vector, float)
    return vector / np.linalg.norm(vector)


class TownsfolkMaterials(MaterialLibrary):
    def define(self):
        return super().define() | {
            "body_skin": self.make("BodySkin", (0.4, 0.25, 0.18), 0.60, colour_map=self.make_cloth_colour("body_skin_colour", FOLK_SKIN, 0.07, 3)),
            "linen": self.make_cloth("Linen", (0.700, 0.655, 0.565), 7),
            "dyed": self.make_cloth("DyedWool", DYE_READY, 13),
            "second": self.make_cloth("SecondWool", DYE_READY, 19),
            "trousers": self.make_cloth("FolkTrousers", DYE_READY, 23),
            "over": self.make_cloth("OverWool", (0.415, 0.370, 0.315), 29),
            "felt": self.make_cloth("HatFelt", (0.300, 0.240, 0.185), 31),
            "cap": self.make_cloth("CapWool", (0.350, 0.200, 0.155), 37),
            "apron_linen": self.make_cloth("ApronLinen", (0.665, 0.625, 0.550), 41),
            "apron": self.make("WorkApron", (0.2, 0.1, 0.05), 0.62, normal=self.leather_normal, colour_map=self.make_work_apron()),
            "rope": self.make_cloth("Cord", (0.500, 0.420, 0.300), 43),
            "boots": self.make("FolkBoots", (0.060, 0.038, 0.025), 0.60, normal=self.leather_normal),
            "pouch": self.make("PouchLeather", (0.130, 0.072, 0.040), 0.55, normal=self.leather_normal),
            "horn": self.make("HornButton", (0.40, 0.31, 0.20), 0.42),
        }

    def make_work_apron(self):
        v, u = np.mgrid[0:512, 0:512] / 512
        colour = np.array([0.400, 0.270, 0.170]) * (1 + 0.34 * fractal_noise(u * 8, v * 9, 5, 5) + 0.10 * fractal_noise(u * 60, v * 60, 2, 9))[..., None]
        worn = smoothstep(0.05, 0.40, fractal_noise(u * 5 + 2, v * 4, 4, 17))[..., None] * 0.45
        dark = smoothstep(0.50, 0.0, v + 0.4 * fractal_noise(u * 6, v * 6, 4, 23))[..., None] * 0.60
        colour = colour * (1 - worn) + np.array([0.500, 0.375, 0.255]) * worn
        return self.save_image("work_apron_colour", colour * (1 - dark) + np.array([0.170, 0.125, 0.095]) * dark)


class CoifShape(VariedHead):
    def __init__(self, builder, variant="0"):
        super().__init__(builder, variant)
        self.size = np.array([1.015, 1.005, 1.010])
        self.jowls = -0.020
        self.coif_opening, self.coif_lift, self.coif_inset = (70, 0.094, 0.094), 0.0235, 0.008

    def drape_coif(self, points):
        x, y, z = np.moveaxis(points, -1, 0)
        puckers = 0.0018 * np.sin(z * 170 + 2.0 * np.sin(x * 60)) * smoothstep(-0.02, 0.05, y)
        return np.stack([x + np.sign(x) * puckers, y + puckers, z], -1)


class DrapeBones:
    def __init__(self, skeleton):
        for side in "LR":
            head, tail = skeleton.bones[f"upper_arm.{side}"][:2]
            skeleton.add_bone(f"drape.{side}", head, tail, f"clavicle.{side}")

    def apply(self, motion, poses):
        for pose in poses:
            for side in "LR":
                self.follow(pose, side)
            pose.solve()

    def follow(self, pose, side):
        shoulder, elbow = pose.heads[f"upper_arm.{side}"], pose.heads[f"forearm.{side}"]
        frame = pose.delta[f"clavicle.{side}"]
        arm = frame.inverted() @ pose.delta[f"upper_arm.{side}"]
        swing = (elbow - shoulder).rotation_difference(arm @ elbow - arm @ shoulder)
        pose.fixed[f"drape.{side}"] = frame @ Matrix.Translation(arm @ shoulder) @ swing.to_matrix().to_4x4() @ Matrix.Translation(-shoulder)


class TownsfolkOutfit(FisherOutfit):
    def __init__(self, builder):
        super().__init__(builder, None)
        self.belt_height = 1.030

    def mantle_point(self, theta, z, lift=0.0):
        return self.shape_point(theta, z, self.mantle_keys, (self.mantle_width, self.mantle_front, self.mantle_back), lift, 2.6)

    def arm_cover_weights(self, points):
        x, _, z = points.T
        arms = smoothstep(0.085, 0.190, np.abs(x)) * smoothstep(1.555, 1.500, z)
        shoulders = (1 - arms) * 0.60 * smoothstep(0.05, 0.14, np.abs(x))
        weights = {"chest": 1 - arms - shoulders}
        for label, mine in (("L", x > 0), ("R", x <= 0)):
            weights[f"drape.{label}"] = arms * mine
            weights[f"clavicle.{label}"] = shoulders * mine
        return weights

    def cloth_uv(self, theta, z):
        return np.stack([theta / np.pi * 7, z * 13], -1)

    def girdle(self, name, height, half, lift):
        first = len(self.builder.parts)
        self.add_belt(name, height, half, lift)
        self.add_buckle(name, 0.0, height, lift, half * 1.5)
        self.builder.parts[first:] = [(obj, self.coat_weights) for obj, _ in self.builder.parts[first:]]

    def build_pouch(self, angle, size):
        wide, deep, tall = size
        spot = self.torso_point(np.array(angle), np.array(self.belt_height - 0.010), 0.030)
        normal = unit(self.normal_at(self.torso_point, angle, self.belt_height) * (1, 1, 0))
        spot = spot + normal * deep * 0.30
        bones = self.coat_weights
        body = [spot + (0, 0, 0.010), spot + (0, 0, -0.012), spot + (0, 0, -tall * 0.55), spot + (0, 0, -tall * 0.90), spot + (0, 0, -tall)]
        pinch = [(wide * 0.62, deep * 0.50), (wide * 0.72, deep * 0.70), (wide, deep), (wide * 0.80, deep * 0.80), (wide * 0.30, deep * 0.30)]
        self.builder.add_tube("PurseBody", body, pinch, self.m["pouch"], bones, 28, lambda t, a: 0.0022 * np.sin(a * 9) * smoothstep(0.5, 0.0, t), rows=18, reference=tuple(normal))
        flap = [spot + (0, 0, 0.014), spot + (0, 0, -0.006), spot + (0, 0, -tall * 0.42)]
        self.builder.add_tube("PurseFlap", flap, [(wide * 0.66, deep * 0.56), (wide * 0.88, deep * 0.92), (wide * 1.05, deep * 1.10)], self.m["pouch"], bones, 28, rows=9, reference=tuple(normal))
        self.builder.add_stud("PurseStud", spot + normal * deep * 1.10 + (0, 0, -tall * 0.36), normal, 0.0065, self.m["horn"], bones)
        self.builder.add_tube("PurseLoop", [spot + (0, 0, 0.030), spot + (0, 0, -0.004)], [(wide * 0.34, 0.0050)] * 2, self.m["strap"], bones, 12, rows=4, reference=tuple(normal))

    def add_sleeve(self, name, side, label, start, length, radii, material, seed=0.0):
        path = self.arm_path(side)
        path[0] += (0, 0, -0.009)
        keys = np.linspace(0, 1, len(path))
        at = np.linspace(start, length, len(path))
        cut = np.stack([monotone_curve(keys, path[:, axis], at) for axis in range(3)], 1)

        def creases(t, angle):
            elbow = np.exp(-0.5 * ((t * length - 0.60) / 0.13) ** 2)
            return 0.0042 * np.sin(t * 44 + 2.4 * np.sin(angle + side + seed)) * elbow + 0.0028 * np.sin(angle * 4 + t * 8 + seed)

        if start == 0:
            cut = np.concatenate([cut[:1] - (side * 0.034, 0, 0.004), cut])
            radii = [(radii[0][0] - 0.005, radii[0][1] - 0.004), *radii]
        self.builder.add_tube(name, cut, radii, material, [f"upper_arm.{label}", f"forearm.{label}"], 36, creases, rows=58)
        return cut[-1], unit(cut[-1] - cut[-2])

    def add_band(self, name, centre, along, half, radii, material, bones):
        wide, deep = radii
        path = [centre - along * half, centre - along * (half - 0.004), centre + along * (half - 0.004), centre + along * half]
        self.builder.add_tube(name, path, [(wide * 0.95, deep * 0.95), (wide, deep), (wide, deep), (wide * 0.95, deep * 0.95)], material, bones, 36, rows=10)

    def build_shoe(self, side, label, height, material):
        bones = [f"shin.{label}", f"foot.{label}"]
        shafts = {0.46: (0.066, 0.071), 0.34: (0.065, 0.070), 0.24: (0.059, 0.064), 0.13: (0.050, 0.056), 0.05: (0.046, 0.059)}
        levels = [height, *(level for level in shafts if level < height - 0.03)]
        path = [(side * float(np.interp(z, [0.05, 0.13, 0.26, 0.40, 0.50], [0.131, 0.130, 0.125, 0.120, 0.116])), float(np.interp(z, [0.05, 0.13, 0.26, 0.40, 0.50], [0.020, 0.024, 0.018, 0.008, -0.004])), z) for z in levels]
        order = sorted(shafts)
        radii = [tuple(float(np.interp(z, order, [shafts[level][axis] for level in order])) for axis in (0, 1)) for z in levels]
        shaft = self.builder.add_tube("shaft", path, radii, material, bones, 36)
        self.fuse(f"Boot.{label}", [shaft, self.add_foot(side, material, bones)], material, bones, 0.006, 5)
        self.build_sole(side, label, bones)
        top, wide = np.array(path[0]), radii[0]
        self.add_band(f"BootFold.{label}", top + (0, 0, -0.018), np.array([0.0, 0, 1]), 0.024, (wide[0] + 0.0050, wide[1] + 0.0050), material, bones)

    def add_shoulder_cloth(self, name, material, low, gap, thickness=0.0050):
        across, rise = np.meshgrid(np.linspace(0, 1, 82), np.linspace(0, 1, 22))
        opening = gap[0] + gap[1] * (1 - rise)
        theta = opening + (2 * np.pi - 2 * opening) * across
        bottom = low(theta)
        z = bottom + (1.556 - bottom) * rise
        folds = 0.0060 * np.sin(theta * 8 + 1.4 * np.sin(theta * 2)) * (1 - rise) ** 1.3
        obj = self.builder.add_grid(name, self.mantle_point(theta, z, folds), material, self.arm_cover_weights, self.cloth_uv(theta, z))
        self.builder.recalculate(obj)
        self.face_outward(obj)
        self.builder.apply_modifier(obj, "SOLIDIFY", thickness=thickness, offset=-1)

    def build_knuckles(self, side, bone, places):
        return


class TownsfolkBuilder(HumanoidBuilder):
    def __init__(self, name, output_dir, headgear, layers):
        super().__init__(name, output_dir)
        self.mesh.detail = 0.6
        self.followers = [DrapeBones(self.skeleton)]
        self.faces = ("1", "2", "3", "4", "5")
        self.headgear = headgear
        self.layers = layers
        self.separate_groups = (*headgear, *layers, *(f"{part}.{face}" for part in ("Head", "Hair") for face in self.faces))

    def create_materials(self):
        return TownsfolkMaterials(self.output_dir / "textures")

    def create_skeleton(self):
        skeleton = HumanoidSkeleton(self.name, shoulder_shift=self.shoulder_shift())
        skeleton.forearm_twist = 0.5
        return skeleton

    def shoulder_shift(self):
        return 0.0

    def bake_passes(self):
        layers = [self.part(name) for name in self.layers]
        (body, hidden), (hats, spare), *others = self.swappable_passes(self.faces, self.headgear)
        others += [([hat], [*spare, *(other for other in hats if other is not hat)]) for hat in hats]
        passes = [([mesh for mesh in body if mesh not in layers], [*hidden, *layers])]
        passes += [([layer], [*hidden, *(other for other in layers if other is not layer)]) for layer in layers]
        return passes + [(meshes, [*covers, *layers]) for meshes, covers in others]

    def create_motions(self):
        return crowd_motions(self.calm_attitude(), self.walking_style())

    def create_falls(self):
        return unarmed_deaths(self.motions[0])

    def calm_attitude(self):
        raise NotImplementedError

    def walking_style(self):
        raise NotImplementedError
