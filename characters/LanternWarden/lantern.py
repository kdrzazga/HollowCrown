import numpy as np

from common.modelling.head import CHIN_HEIGHT


class LanternHelm:
    def __init__(self, builder):
        self.builder = builder
        self.m = builder.materials
        self.corners = np.arange(8) * np.pi / 4
        self.heights = (-0.050, -0.020, 0.060, 0.130, 0.205, 0.232)

    def outline(self, height):
        wide = np.interp(height, self.heights, [0.094, 0.103, 0.114, 0.118, 0.113, 0.108])
        front = np.interp(height, self.heights, [0.120, 0.140, 0.150, 0.149, 0.138, 0.130])
        back = np.interp(height, self.heights, [0.104, 0.112, 0.124, 0.130, 0.126, 0.120])
        return wide, front, back

    def corner(self, index, height, lift=0.0):
        wide, front, back = self.outline(height)
        turn = self.corners[index % 8]
        forward = np.cos(turn) * ((front if np.cos(turn) > 0 else back) + lift)
        return np.array([np.sin(turn) * (wide + lift) * 1.02, 0.004 - forward, height + CHIN_HEIGHT])

    def pane_point(self, index, across, height, lift=0.0):
        first, second = self.corner(index, height), self.corner(index + 1, height)
        normal = np.cross(second - first, (0, 0, 1.0))
        normal /= np.linalg.norm(normal)
        middle = (first + second) / 2 - np.array([0, 0.004, 0])
        normal *= np.sign(normal[:2] @ middle[:2])
        return first + (second - first) * across + normal * lift

    def build(self):
        self.build_panes()
        self.build_roof()
        self.build_ribs()
        for index in range(8):
            self.build_openings(index)
        self.build_keel()

    def flat(self, name, points, material, **settings):
        obj = self.builder.add_grid(name, points, material, ["head"], **settings)
        self.builder.recalculate(obj)
        for polygon in obj.data.polygons:
            polygon.use_smooth = False
        return obj

    def build_panes(self):
        rings = np.array([[self.corner(index, height) for index in range(8)] for height in self.heights])
        obj = self.flat("Helm", rings, self.m["helm"], wrap=True)
        self.builder.apply_modifier(obj, "SOLIDIFY", thickness=0.004, offset=-1)

    def build_roof(self):
        middle = np.array([0, 0.002, 0.0])
        rings = []
        for height, share in ((0.228, 1.11), (0.238, 1.11), (0.262, 0.80), (0.290, 0.44), (0.312, 0.17)):
            ring = np.array([self.corner(index, 0.232) for index in range(8)])
            flat = middle + (ring - middle) * (share, share, 0)
            rings.append(flat + np.array([0, 0, height + CHIN_HEIGHT]))
        self.flat("Helm.Roof", np.array(rings), self.m["helm"], wrap=True, cap_start=True, cap_end=True)
        eave = np.array([rings[1][index % 8] for index in range(9)])
        for index in range(8):
            ridge = np.array([ring[index] for ring in rings[1:]])
            self.builder.add_tube(f"Helm.Ridge.{index}", ridge, [0.0038] * 4, self.m["brass"], ["head"], 8, rows=10, reference=(0.3, 0.9, 0.1))
            self.builder.add_tube(f"Helm.Eave.{index}", eave[index : index + 2], [0.0048] * 2, self.m["brass"], ["head"], 8, rows=3, reference=(0, 0, 1))
        top = np.array([0, 0.002, 0.310 + CHIN_HEIGHT])
        self.builder.add_tube("Helm.Cap", [top, top + (0, 0, 0.010), top + (0, 0, 0.018)], [0.020, 0.018, 0.009], self.m["brass"], ["head"], 16, rows=8)
        turn = np.linspace(0, 2 * np.pi, 25)
        ring = np.stack([0.020 * np.cos(turn), np.full(25, 0.002), 0.346 + CHIN_HEIGHT + 0.020 * np.sin(turn)], 1)
        self.builder.add_tube("Helm.Ring", ring, [0.0036] * 25, self.m["brass"], ["head"], 8, rows=40, reference=(0, 1, 0))

    def build_ribs(self):
        for index in range(8):
            rib = np.array([self.corner(index, height, 0.001) for height in self.heights])
            self.builder.add_tube(f"Helm.Rib.{index}", rib, [0.0050] * 6, self.m["brass"], ["head"], 8, rows=18, reference=(0.3, 0.9, 0.1))
            for height in (-0.048, 0.030):
                edge = [self.pane_point(index, across, height, 0.001) for across in (0.0, 1.0)]
                self.builder.add_tube(f"Helm.Bar.{index}.{height}", edge, [0.0036] * 2, self.m["brass"], ["head"], 8, rows=3, reference=(0, 0, 1))

    def slot(self, name, index, left, right, low, high):
        points = np.array([[self.pane_point(index, across, height, 0.0012) for across in (left, right)] for height in (low, high)])
        obj = self.flat(name, points, self.m["hollow"])
        centre = points.mean((0, 1)) - (0, 0.004, CHIN_HEIGHT)
        if obj.data.polygons[0].normal.dot((centre[0], centre[1], 0)) < 0:
            obj.data.flip_normals()

    def build_openings(self, index):
        if index in (0, 7):
            near, far = (0.10, 0.94) if index == 0 else (0.06, 0.90)
            self.slot(f"Helm.Eye.{index}", index, near, far, 0.1085, 0.1235)
            for slit, across in enumerate(np.linspace(0.24, 0.78, 4)):
                self.slot(f"Helm.Breath.{index}.{slit}", index, across - 0.030, across + 0.030, 0.043, 0.085)
        else:
            for slit, across in enumerate((0.28, 0.50, 0.72)):
                self.slot(f"Helm.Window.{index}.{slit}", index, across - 0.032, across + 0.032, 0.060, 0.190)

    def build_keel(self):
        path = [self.corner(0, height, 0.003) for height in (0.030, 0.060, 0.105)]
        self.builder.add_tube("Helm.Keel", path, [(0.0110, 0.0050), (0.0100, 0.0055), (0.0060, 0.0045)], self.m["brass"], ["head"], 10, rows=10, reference=(0, 1, 0))
        path = [self.corner(0, height, 0.003) for height in (0.126, 0.170, 0.230)]
        self.builder.add_tube("Helm.Brow", path, [(0.0060, 0.0045), (0.0100, 0.0055), (0.0110, 0.0050)], self.m["brass"], ["head"], 10, rows=10, reference=(0, 1, 0))


class BeltLantern:
    def __init__(self, builder, hook, weights):
        self.builder = builder
        self.m = builder.materials
        self.hook = np.asarray(hook, float)
        self.weights = weights

    def build(self):
        top = self.hook - (0, 0, 0.050)
        self.builder.add_tube("LanternChain", [self.hook, (self.hook + top) / 2, top], [0.0030] * 3, self.m["brass"], self.weights, 8, rows=8)
        turn = np.arange(6) * np.pi / 3
        for name, rise, profile in (("Roof", 0.0, (0.008, 0.034)), ("Base", -0.094, (0.034, 0.030))):
            levels = (rise, rise - 0.020)
            rings = np.array([[top + (size * np.cos(angle), size * np.sin(angle), level) for angle in turn] for size, level in zip(profile, levels)])
            obj = self.builder.add_grid(f"Lantern{name}", rings, self.m["brass"], self.weights, wrap=True, cap_start=True, cap_end=True)
            self.builder.recalculate(obj)
        for index, angle in enumerate(turn):
            foot = top + np.array([0.029 * np.cos(angle), 0.029 * np.sin(angle), 0])
            self.builder.add_tube(f"LanternPost.{index}", [foot - (0, 0, 0.016), foot - (0, 0, 0.098)], [0.0030] * 2, self.m["brass"], self.weights, 6, rows=2)
        self.builder.add_tube("LanternCandle", [top - (0, 0, 0.096), top - (0, 0, 0.058)], [0.0125] * 2, self.m["wax"], self.weights, 12, rows=3)
        self.builder.add_tube("LanternFlame", [top - (0, 0, 0.058), top - (0, 0, 0.048), top - (0, 0, 0.026)], [0.0030, 0.0070, 0.0008], self.m["flame"], self.weights, 10, rows=10)
