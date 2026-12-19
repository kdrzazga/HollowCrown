import sys
import traceback
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from common.modelling.character import HumanoidBuilder
from common.modelling.houndfall import hound_falls
from common.modelling.houndplay import hound_motions
from common.modelling.sculpting import MaterialLibrary, fractal_noise, smoothstep, value_noise
from GuardDog.hound import HoundBody, HoundSkeleton


class HoundMaterials(MaterialLibrary):
    def define(self):
        return super().define() | {
            "coat": self.make("DogCoat", (0.8, 0.8, 0.8), 0.78, normal=self.make_fur_normal(), colour_map=self.make_fur()),
            "nose": self.make("DogNose", (0.018, 0.015, 0.016), 0.30, normal=self.leather_normal),
            "gums": self.make("DogGums", (0.200, 0.050, 0.055), 0.35),
            "tongue": self.make("DogTongue", (0.440, 0.130, 0.140), 0.40),
            "teeth": self.make("DogTeeth", (0.720, 0.660, 0.520), 0.35),
            "eye": self.make("EyesAmber", (0.260, 0.115, 0.020), 0.08),
            "pupil": self.make("EyesPupil", (0.005, 0.004, 0.004), 0.05),
            "claw": self.make("DogClaws", (0.040, 0.032, 0.028), 0.40),
            "collar": self.make("CollarLeather", (0.085, 0.040, 0.022), 0.48, normal=self.leather_normal),
            "iron": self.make("CollarIron", (0.280, 0.275, 0.280), 0.40, metallic=0.95),
        }

    def make_fur(self):
        ys, xs = np.mgrid[0:512, 0:512] / 512
        strands = 0.10 * value_noise(xs * 110, ys * 26, 5) + 0.07 * value_noise(xs * 190, ys * 44, 8) + 0.05 * fractal_noise(xs * 9, ys * 9, 3, 2)
        return self.save_image("fur_colour", np.repeat((0.86 + strands)[..., None], 3, axis=2))

    def make_fur_normal(self):
        ys, xs = np.mgrid[0:512, 0:512] / 512
        return self.normal_from_height("fur_normal", value_noise(xs * 110, ys * 26, 5) + 0.6 * value_noise(xs * 190, ys * 44, 8), 0.55)


class CoatPainter:
    def paint(self, mesh):
        x, y, z = np.array([vertex.co for vertex in mesh.data.vertices]).T
        muzzle = smoothstep(-0.600, -0.665, y) * smoothstep(0.900, 0.862, z)
        ears = smoothstep(0.066, 0.084, np.abs(x)) * smoothstep(-0.500, -0.530, y) * smoothstep(0.800, 0.815, z)
        saddle = smoothstep(0.585, 0.690, z + 0.030 * fractal_noise(x * 30, y * 22, 3, 6)) * smoothstep(-0.470, -0.400, y)
        socks = smoothstep(0.150, 0.060, z)
        stripes = smoothstep(0.10, 0.32, value_noise(y * 34 + 6 * np.sin(z * 14) + x * 8, z * 7, 9)) * smoothstep(0.28, 0.42, z) * smoothstep(-0.560, -0.500, y)
        tone = 1 - np.maximum.reduce([0.86 * muzzle, 0.80 * ears, 0.55 * saddle, 0.45 * socks, 0.50 * stripes])
        data = mesh.data.color_attributes["Occlusion"].data
        values = np.empty(len(data) * 4, np.float32)
        data.foreach_get("color", values)
        values = values.reshape(-1, 4)
        values[:, :3] *= tone[:, None]
        data.foreach_set("color", values.ravel())


class GuardDogBuilder(HumanoidBuilder):
    def __init__(self):
        super().__init__("GuardDog", Path(__file__).resolve().parent)
        self.separate_groups = ("Collar", "Harness")

    def create_materials(self):
        return HoundMaterials(self.output_dir / "textures")

    def create_skeleton(self):
        return HoundSkeleton(self.name)

    def bake_passes(self):
        return self.lone_passes({"Collar": [], "Harness": []})

    def sculpt(self):
        HoundBody(self.mesh, self.skeleton).build()

    def weather(self):
        CoatPainter().paint(self.part("DogCoat"))

    def create_motions(self):
        return hound_motions()

    def create_falls(self):
        return hound_falls(self.fighting_guard())


if __name__ == "__main__":
    try:
        GuardDogBuilder().build()
    except Exception:
        traceback.print_exc()
        sys.exit(1)
