import numpy as np

from common.modelling.sculpting import fractal_noise, smoothstep


class RoundShield:
    def __init__(self, builder, skeleton):
        self.builder = builder
        self.m = builder.materials
        self.bones = ["forearm.L"]
        elbow, wrist = (np.array(skeleton.bones[bone][0], float) for bone in ("forearm.L", "hand.L"))
        self.along = (wrist - elbow) / np.linalg.norm(wrist - elbow)
        back = np.array([0.0, 1.0, 0.0])
        back -= self.along * (back @ self.along)
        back /= np.linalg.norm(back)
        outward = np.cross(back, self.along)
        outward *= np.sign(outward[0])
        turn = np.radians(30)
        self.normal = outward * np.cos(turn) + back * np.sin(turn)
        self.up = outward * np.sin(turn) - back * np.cos(turn)
        self.radius, self.dome, self.gap = 0.270, 0.048, 0.070
        self.arm = elbow + self.along * 0.170
        self.centre = self.arm + self.normal * self.gap

    def point(self, across, rise, lift=0.0):
        share = np.hypot(across, rise) / self.radius
        bulge = self.dome * (1 - share**2) + lift
        return self.centre + np.multiply.outer(across, -self.along) + np.multiply.outer(rise, self.up) + np.multiply.outer(bulge, self.normal)

    def disc(self, name, material, inner, outer, lift, rows):
        radius, angle = np.meshgrid(np.linspace(inner, outer, rows), np.linspace(0, 2 * np.pi, 65), indexing="ij")
        across, rise = radius * np.cos(angle), radius * np.sin(angle)
        uv = np.stack([across, rise], -1) / self.radius / 2 + 0.5
        obj = self.builder.add_grid(name, self.point(across, rise, lift), material, self.bones, uv)
        self.builder.weld(obj)
        if sum(polygon.normal.dot(tuple(self.normal)) * polygon.area for polygon in obj.data.polygons) < 0:
            obj.data.flip_normals()
        return obj

    def build(self):
        board = self.disc("ShieldFace", self.m["shield_paint"], 0.0005, self.radius, 0.0, 12)
        board.data.materials.append(self.m["wood"])
        self.builder.apply_modifier(board, "SOLIDIFY", thickness=0.010, offset=-1, material_offset=1)
        self.disc("ShieldCrown", self.m["crown_badge"], 0.0005, self.radius * 0.80, 0.0015, 10)
        self.build_rim()
        self.build_straps()

    def build_rim(self):
        angle = np.linspace(0, 2 * np.pi, 73)
        rim = self.point(self.radius * np.cos(angle), self.radius * np.sin(angle), -0.004)
        self.builder.add_tube("ShieldRim", rim, [(0.0095, 0.0095)] * 73, self.m["steel"], self.bones, 10, rows=110, reference=tuple(self.normal))
        for index, turn in enumerate(np.linspace(0, 2 * np.pi, 16, endpoint=False)):
            spot = self.point(np.array(0.238 * np.cos(turn)), np.array(0.238 * np.sin(turn)), 0.002)
            self.builder.add_stud(f"ShieldNail.{index}", spot, self.normal, 0.0072, self.m["steel"], self.bones)

    def build_straps(self):
        for index, (reach, size) in enumerate(((-0.095, 0.066), (0.045, 0.058))):
            angle = np.linspace(-2.05, 2.05, 15)
            middle = self.arm + self.along * reach
            path = [middle - self.normal * size * np.cos(turn) + self.up * size * np.sin(turn) for turn in angle]
            ends = [path[0] + self.normal * 0.055, *path, path[-1] + self.normal * 0.055]
            self.builder.add_tube(f"ShieldStrap.{index}", ends, [(0.0030, 0.0150)] * len(ends), self.m["strap"], self.bones, 10, rows=34, reference=tuple(self.along))
        grip = self.arm + self.along * 0.175
        bar = [grip + self.up * side * 0.060 + self.normal * lift for side, lift in ((-1, 0.095), (-1, 0.030), (0, 0.004), (1, 0.030), (1, 0.095))]
        self.builder.add_tube("ShieldGrip", bar, [0.0075] * 5, self.m["strap"], self.bones, 10, rows=22, reference=tuple(self.along))


def shield_paint(library):
    size = 512
    ys, xs = np.mgrid[0:size, 0:size] / (size - 1) * 2 - 1
    radius = np.hypot(xs, ys)
    planks = 0.04 * np.exp(-0.5 * (((xs * 3.5) % 1 - 0.5) / 0.03) ** 2)
    tone = 0.80 * (1 + 0.16 * fractal_noise(xs * 6, ys * 6, 4, 3) - planks)
    colour = np.repeat(tone[..., None], 3, 2)
    worn = smoothstep(0.30, 0.46, fractal_noise(xs * 9 + 3, ys * 9, 4, 8) + 0.16 * smoothstep(0.7, 1.0, radius))
    colour = colour * (1 - 0.55 * worn[..., None])
    return library.make("ShieldPaint", (0.5, 0.5, 0.5), 0.62, colour_map=library.save_image("shield_paint", colour))


def crown_badge(library):
    size = 512
    ys, xs = np.mgrid[0:size, 0:size] / (size - 1) * 2 - 1
    ax = np.abs(xs)
    band = (ax < 0.50) & (np.abs(ys + 0.34) < 0.075)
    line = (ax < 0.50) & (np.abs(ys + 0.205) < 0.022)
    middle = (ax < 0.17 * np.clip((0.36 - ys) / 0.50, 0, 1) + 0.012) & (ys > -0.16) & (ys < 0.36)
    lean = ax - 0.36 - 0.16 * (ys + 0.16)
    outer = (np.abs(lean) < 0.13 * np.clip((0.24 - ys) / 0.40, 0, 1) + 0.010) & (ys > -0.16) & (ys < 0.24)
    beads = (np.hypot(xs, ys - 0.42) < 0.062) | (np.hypot(ax - 0.425, ys - 0.30) < 0.054)
    ring = np.abs(np.hypot(xs, ys) - 0.88) < 0.030
    mask = (band | line | middle | outer | beads | ring).astype(float)
    mask *= smoothstep(-0.62, -0.40, fractal_noise(xs * 8 + 4, ys * 8, 4, 2))
    pixels = np.concatenate([np.broadcast_to(np.array([0.88, 0.68, 0.30]), (size, size, 3)), mask[..., None]], -1)
    return library.make("CrownBadge", (1, 1, 1), 0.50, colour_map=library.save_image("crown_badge", pixels), alpha=True)
