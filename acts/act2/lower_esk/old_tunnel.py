from game.modelling.masonry import Masonry


class OldTunnel:
    def __init__(self, part, marker, floor):
        self.part, self.marker, self.floor = part, marker, floor
        self.wall_x = 69.6, 70.0
        self.opening = -18.1, -16.3
        self.height, self.thickness = 2.6, 0.4
        self.end = 57.0

    @property
    def gap(self):
        return *self.opening, self.floor, self.floor + self.height

    def build(self):
        (south, north), floor, thick = self.opening, self.floor, self.thickness
        ceiling, entrance = floor + self.height, self.wall_x[0]
        self.part("Solid_TunnelFloor").box((self.end, self.wall_x[1]), (south - thick, north + thick), (floor - 0.6, floor), "tuff")
        shell = Masonry(self.part("Solid_TunnelWalls"))
        for side in ((south - thick, south), (north, north + thick)):
            shell.wall_along_x((self.end, entrance), side, (floor, ceiling), "tuff")
        shell.wall_along_y((self.end - thick, self.end), (south - thick, north + thick), (floor, ceiling), "tuff")
        self.part("Solid_TunnelCeiling").box((self.end - thick, entrance), (south - thick, north + thick), (ceiling, ceiling + thick), "tuff")
        self.part("Solid_StonePassage").box((self.wall_x[0] + 0.05, self.wall_x[1]), self.opening, (floor, ceiling), "tuff")
        lamp = self.part("Decor_TunnelLamp")
        lamp.block((64.0, north - 0.12, ceiling - 0.9), (0.06, 0.24, 0.06), "iron")
        lamp.block((64.0, north - 0.24, ceiling - 0.84), (0.2, 0.2, 0.28), "brass")
        bones = self.part("Decor_TunnelBones")
        for x, y, size in ((67.2, south + 0.25, (0.7, 0.2, 0.08)), (62.1, north - 0.3, (0.4, 0.3, 0.14)), (58.6, south + 0.4, (0.9, 0.4, 0.10))):
            bones.block((x, y, floor), size, "bone")

    def place_markers(self):
        middle = sum(self.opening) / 2
        self.marker("Light_Tunnel", (64.0, middle, self.floor + self.height - 0.7))
        self.marker("TunnelEnd", (61.5, middle, self.floor))
        self.marker("PassageWall", (self.wall_x[1], self.opening[1] + 0.4, self.floor))
        walk = (89.0, -4.9, 0), (89.0, -7.4, 0), (89.0, -9.8, 0), (91.6, -10.4, 0), (91.4, -12.6, 0), (91.0, -12.6, 0), (83.2, -12.6, self.floor), (82.0, -14.3, self.floor), (76.0, -14.3, self.floor), (76.0, -17.4, self.floor), (72.6, -17.4, self.floor), (70.9, -15.8, self.floor)
        for number, place in enumerate(walk, 1):
            self.marker(f"MonkWalk_{number}", place)
