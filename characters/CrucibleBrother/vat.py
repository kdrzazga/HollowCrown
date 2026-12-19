import numpy as np


class CrucibleVat:
    def __init__(self, builder):
        self.builder = builder
        self.m = builder.materials
        self.radius = 0.560
        self.floor, self.ceiling = 0.170, 2.420
        self.name = "Vat"

    def build(self):
        self.build_stand("Base", [(0.000, 0.700), (0.070, 0.700), (0.085, 0.680), (0.120, 0.640), (0.150, 0.625), (self.floor, 0.600)])
        self.build_stand("Lid", [(self.ceiling, 0.600), (2.450, 0.625), (2.500, 0.625), (2.540, 0.560), (2.580, 0.330), (2.600, 0.150)])
        for height in (self.floor, self.ceiling):
            self.ring(f"Rim.{height}", height, self.radius + 0.014, 0.022, self.m["brass"])
        self.ring("LeyRing", 0.104, 0.664, 0.010, self.m["leyiron"])
        angle, height = np.meshgrid(np.linspace(0, 2 * np.pi, 72, endpoint=False), np.linspace(self.floor, self.ceiling, 4))
        glass = np.stack([self.radius * np.cos(angle), self.radius * np.sin(angle), height], -1)
        self.builder.recalculate(self.builder.add_grid("Glass", glass, self.m["glass"], [], wrap=True))
        for index in range(4):
            turn = np.pi / 4 + index * np.pi / 2
            spot = np.array([np.cos(turn), np.sin(turn), 0]) * (self.radius + 0.034)
            self.builder.add_tube(f"Strut.{index}", [spot + (0, 0, self.floor - 0.02), spot + (0, 0, self.ceiling + 0.02)], [0.0130] * 2, self.m["brass"], [], 14, rows=6)
            for level in (0.30, 1.30, 2.30):
                self.builder.add_tube(f"StrutJoint.{index}.{level}", [spot + (0, 0, level - 0.020), spot + (0, 0, level), spot + (0, 0, level + 0.020)], [0.0160, 0.0220, 0.0160], self.m["brass"], [], 14, rows=8)
        for index, turn in enumerate((1.2, 1.57, 1.94)):
            out = np.array([np.cos(turn), np.sin(turn), 0])
            path = [(0, 0, 2.590) + out * 0.10, (0, 0, 2.700) + out * 0.16, (0, 0, 2.690) + out * 0.52, (0, 0, 2.350) + out * 0.665, (0, 0, 1.000) + out * 0.680, (0, 0, 0.100) + out * 0.675]
            self.builder.add_tube(f"Pipe.{index}", path, [0.0230] * 6, self.m["iron"], [], 16, rows=90, reference=(-np.sin(turn), np.cos(turn), 0))

    def build_stand(self, name, profile):
        rings = [np.stack([radius * np.cos(angle), radius * np.sin(angle), np.full(64, height)], -1) for height, radius in profile for angle in [np.linspace(0, 2 * np.pi, 64, endpoint=False)]]
        self.builder.recalculate(self.builder.add_grid(name, np.stack(rings), self.m["iron"], [], wrap=True, cap_start=True, cap_end=True))

    def ring(self, name, height, radius, thickness, material):
        turn = np.linspace(0, 2 * np.pi, 65)
        self.builder.add_tube(name, np.stack([radius * np.cos(turn), radius * np.sin(turn), np.full(65, height)], -1), [thickness] * 65, material, [], 14, rows=100, reference=(0, 0, 1))
