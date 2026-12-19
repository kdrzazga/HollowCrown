import numpy as np


class GraftLines:
    def __init__(self, builder, outfit):
        self.builder = builder
        self.outfit = outfit
        self.metal = builder.materials["leyiron"]

    def line(self, name, points, width, bones):
        points = np.asarray(points, float)
        self.builder.add_tube(name, points, [(width, width)] * len(points), self.metal, bones, 8, rows=max(8, len(points) * 2), reference=(0.31, 0.17, 0.93))

    def limb(self, path, radii):
        path, radii = np.asarray(path, float), np.asarray(radii, float)

        def at(share, angle, lift=0.0):
            place = np.multiply.outer(np.clip(share, 0, 1), np.ones(1))[..., 0] * (len(path) - 1)
            low = np.minimum(place.astype(int), len(path) - 2)
            rest = (place - low)[..., None]
            centre = path[low] * (1 - rest) + path[low + 1] * rest
            size = radii[low] * (1 - rest) + radii[low + 1] * rest + lift
            along = path[-1] - path[0]
            along /= np.linalg.norm(along)
            front = np.array([0, -1.0, 0]) + along * along[1]
            front /= np.linalg.norm(front)
            side = np.cross(front, along)
            return centre + side * (np.sin(angle) * size[..., 0])[..., None] + front * (np.cos(angle) * size[..., 1])[..., None]

        return at

    def build(self, vambraces, greaves, cuisses):
        self.build_ironhand(self.limb(*vambraces["L"]))
        self.build_wardweave(self.limb(*vambraces["L"]))
        for label, sign in (("L", 1), ("R", -1)):
            self.build_stormstride(label, sign, self.limb(*greaves[label]), self.limb(*cuisses[label]))
        self.build_ward_light()

    def build_ironhand(self, surface):
        for index, angle in enumerate((-2.2, -1.4, -0.6, 0.2, 1.0, 1.8)):
            share = np.array([0.06, 0.34, 0.42, 0.66, 0.74, 0.97])
            turn = angle + 0.22 * np.array([0, 0, 1, 1, 0, 0]) * (-1) ** index
            self.line(f"Graft.Ironhand.{index}", surface(share, turn, 0.0022), 0.0022, ["forearm.L"])
        shift = self.outfit.arm_shift
        for index, y in enumerate((-0.078, -0.055, -0.032, -0.011)):
            self.builder.add_stud(f"Graft.Ironhand.Knuckle.{index}", (0.3640 + shift, y, 0.876), (1, 0, 0.2), 0.0082, self.metal, ["hand.L"])
            self.line(f"Graft.Ironhand.Bone.{index}", [(0.3610 + shift, y, 0.880), (0.3645 + shift, y * 0.8 - 0.008, 0.912), (0.3600 + shift, y * 0.5 - 0.020, 0.945)], 0.0020, ["hand.L"])

    def build_wardweave(self, surface):
        share = np.linspace(0.05, 0.97, 22)
        for index, start in enumerate(np.linspace(0, 2 * np.pi, 4, endpoint=False)):
            for way in (1, -1):
                self.line(f"Graft.Wardweave.{index}.{way}", surface(share, start + way * share * 3.6, 0.0022), 0.0017, ["forearm.L"])
        shift = self.outfit.arm_shift
        turn = np.linspace(0, 2 * np.pi, 25)
        for index, size in enumerate((0.0230, 0.0125)):
            ring = np.stack([np.full(25, 0.3655 + shift), -0.043 + size * np.cos(turn), 0.915 + size * np.sin(turn)], 1)
            self.line(f"Graft.Wardweave.Ring.{index}", ring, 0.0018, ["hand.L"])

    def build_stormstride(self, label, sign, greave, cuisse):
        for part, surface, bone in (("Greave", greave, f"shin.{label}"), ("Cuisse", cuisse, f"thigh.{label}")):
            for index, angle in enumerate((-0.75, 0.0, 0.75)):
                share = np.linspace(0.05, 0.95, 16)
                wave = angle + 0.16 * np.sin(share * 9 + index)
                self.line(f"Graft.Stormstride.{part}.{label}.{index}", surface(share, wave, 0.0022), 0.0024, [bone])

    def build_ward_light(self):
        centre = np.array([0.345 + self.outfit.arm_shift - 0.16, -0.045, 0.880])
        radius = 0.34

        def dome(across, rise):
            return centre + np.stack([0.5 * (across**2 + rise**2), across, rise], -1)

        corner = np.radians(np.arange(7) * 60.0)
        cell = 0.085
        seen = set()
        for column in range(-4, 5):
            for row in range(-4, 5):
                middle = np.array([1.5 * cell * column, np.sqrt(3) * cell * (row + column / 2)])
                if np.hypot(*middle) > radius - cell * 0.6:
                    continue
                spots = middle + cell * np.stack([np.cos(corner), np.sin(corner)], 1)
                for first, second in zip(spots, spots[1:]):
                    key = tuple(np.round((first + second) / 2, 3) + 0.0)
                    if key in seen:
                        continue
                    seen.add(key)
                    self.builder.add_tube(f"WardLight.{len(seen)}", dome(*np.linspace(first, second, 3).T), [0.0026] * 3, self.builder.materials["wardlight"], ["hand.L"], 6, rows=3, reference=(1, 0, 0))
        turn = np.linspace(0, 2 * np.pi, 61)
        self.builder.add_tube("WardLight.Rim", dome(radius * np.cos(turn), radius * np.sin(turn)), [0.0045] * 61, self.builder.materials["wardlight"], ["hand.L"], 8, rows=72, reference=(1, 0, 0))
