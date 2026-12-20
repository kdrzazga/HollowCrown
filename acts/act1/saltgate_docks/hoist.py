import math

from mathutils import Vector


class Hoist:
    def __init__(self, part, marker):
        self.part = part
        self.marker = marker
        self.load = Vector((7.9, 11.0, 4.0))
        self.deck_half, self.deck_height = 1.1, 0.14
        self.hook_height = 6.2
        self.beam_floor, self.beam_top = 7.0, 7.25
        self.axle = 6.75
        self.wheel = 0.14
        self.rope = 0.022
        self.loft = 3.2
        self.cabinet = Vector((6.75, 15.75, self.loft))
        self.cabinet_height = 1.35
        self.lever = 6.4, 15.02, self.loft + 1.25
        self.lamp = 6.75, 16.9, 5.1
        self.crates = (-0.55, -0.55, 0.95), (0.55, -0.55, 0.90), (-0.55, 0.55, 0.88), (0.55, 0.55, 0.94)
        self.small_crate = 0.56, 0.56, 0.60
        self.along = Vector((self.cabinet.x - self.load.x, self.cabinet.y - self.load.y, 0)).normalized()
        self.aside = Vector((-self.along.y, self.along.x, 0))
        self.near = Vector((self.load.x, self.load.y, self.axle)) + self.along * self.wheel
        self.far = Vector((self.cabinet.x, self.cabinet.y, self.axle)) - self.along * self.wheel
        self.up = Vector((0, 0, 1))

    def build(self):
        self.build_beams()
        self.build_pulleys()
        self.build_load()
        self.build_rope()
        self.build_cabinet()
        self.build_lamp()
        self.place_markers()

    def build_beams(self):
        beams = self.part("Decor_HoistBeams")
        x = self.load.x
        beams.box((x - 0.11, x + 0.11), (3.6, 16.4), (self.beam_floor, self.beam_top), "planks")
        beams.box((6.4, x - 0.11), (self.far.y - 0.10, self.far.y + 0.10), (self.beam_floor, self.beam_top - 0.05), "planks")

    def build_pulleys(self):
        pulleys = self.part("Decor_Pulleys")
        for center in (self.near, self.far):
            self.disc(pulleys, center, self.wheel - self.rope, 0.035, "planks")
            for side in (-1, 1):
                self.disc(pulleys, center + self.aside * 0.042 * side, self.wheel + 0.03, 0.008, "steel")
                self.plate(pulleys, center + self.aside * 0.062 * side)
            self.disc(pulleys, center, 0.022, 0.085, "iron")

    def disc(self, part, center, radius, half_width, material):
        part.tube((center - self.aside * half_width, center + self.aside * half_width), radius, 20, material)

    def plate(self, part, center):
        along, aside = self.along * 0.035, self.aside * 0.008
        low, high = self.axle - 0.05, self.beam_floor
        corners = [Vector((center.x, center.y, height)) + along * i + aside * j for height in (low, high) for j in (-1, 1) for i in (-1, 1)]
        part.solid(corners, [(0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)], "iron")

    def build_load(self):
        x, y, floor = self.load
        half, top = self.deck_half, floor + self.deck_height
        deck = self.part("Solid_TrapDeck")
        deck.box((x - half, x + half), (y - half, y + half), (floor + 0.07, top), "planks")
        for shift in (-0.8, 0, 0.8):
            deck.box((x + shift - 0.08, x + shift + 0.08), (y - half, y + half), (floor, floor + 0.07), "planks")
        slings = self.part("Decor_TrapSlings")
        hook = Vector((x, y, self.hook_height))
        for across, deep in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            foot = Vector((x + across * (half - 0.04), y + deep * (half - 0.04), top))
            slings.tube((foot, hook), self.rope * 0.8, 8, "rope")
            slings.tube((foot, foot + self.up * 0.05), 0.04, 10, "iron")
        slings.tube((hook - self.up * 0.06, hook + self.up * 0.06), 0.05, 10, "iron")
        for index, (across, deep, size) in enumerate(self.crates, 1):
            self.build_crate(index, Vector((x + across, y + deep, top)), size)
        across, deep, size = self.small_crate
        self.build_crate(len(self.crates) + 1, Vector((x + across, y + deep, top + self.crates[-1][2])), size)

    def build_crate(self, index, place, size):
        self.part(f"Solid_TrapCrate_{index}").block(place, (size, size, size), "crate")
        self.marker(f"TrapCrate_{index}", place)

    def build_rope(self):
        hook = Vector((self.load.x, self.load.y, self.hook_height))
        lift = self.up * self.wheel
        self.part("Decor_TrapRopeLoad").tube((hook, self.near - self.along * self.wheel), self.rope, 8, "rope")
        self.part("Decor_TrapRopeSpan").tube((self.near + lift, self.far + lift), self.rope, 8, "rope")
        self.part("Decor_TrapRopeTail").tube((self.far + self.along * self.wheel, self.cabinet + self.up * (self.cabinet_height - 0.02)), self.rope, 8, "rope")
        self.part("Decor_TrapRopeNearBend").tube(self.bend(self.near, -1), self.rope, 8, "rope")
        self.part("Decor_TrapRopeFarBend").tube(self.bend(self.far, 1), self.rope, 8, "rope")

    def bend(self, center, direction):
        angles = [math.radians(90 * step / 6) for step in range(7)]
        return [center + (self.along * direction * math.cos(angle) + self.up * math.sin(angle)) * self.wheel for angle in angles]

    def build_cabinet(self):
        _, y, floor = self.cabinet
        top = floor + self.cabinet_height
        cabinet = self.part("Solid_Cabinet")
        cabinet.box((6.4, 7.06), (y - 0.40, y + 0.40), (floor + 0.08, top - 0.05), "greywood")
        cabinet.box((6.4, 7.0), (y - 0.37, y + 0.37), (floor, floor + 0.08), "darkgreywood")
        cabinet.box((6.4, 7.11), (y - 0.44, y + 0.44), (top - 0.05, top), "darkgreywood")
        details = self.part("Decor_CabinetDetails")
        for side in (-1, 1):
            low, high = sorted((y + side * 0.015, y + side * 0.37))
            details.box((7.06, 7.085), (low, high), (floor + 0.13, top - 0.10), "darkgreywood")
            details.box((7.085, 7.11), tuple(sorted((y + side * 0.05, y + side * 0.075))), (floor + 0.62, floor + 0.78), "brass")
            for height in (0.28, 1.05):
                details.box((7.085, 7.092), tuple(sorted((y + side * 0.20, y + side * 0.37))), (floor + height, floor + height + 0.04), "iron")
        details.tube((self.cabinet + self.up * (self.cabinet_height - 0.01), self.cabinet + self.up * (self.cabinet_height + 0.03)), 0.055, 12, "iron")
        wall, lever, height = self.lever
        details.box((wall, wall + 0.03), (lever + 0.16, y - 0.40), (height - 0.15, height - 0.12), "steel")

    def build_lamp(self):
        x, y, height = self.lamp
        lamp = self.part("Decor_LoftLantern")
        lamp.block((x, y, height), (0.22, 0.22, 0.30), "flame")
        lamp.block((x, y, height + 0.30), (0.28, 0.28, 0.05), "iron")
        lamp.box((6.4, x + 0.02), (y - 0.02, y + 0.02), (height + 0.35, height + 0.39), "iron")

    def place_markers(self):
        lift = self.up * self.wheel
        self.marker("TrapLoad", self.load)
        self.marker("TrapHook", (self.load.x, self.load.y, self.hook_height))
        self.marker("TrapRopeNear", self.near + lift)
        self.marker("TrapRopeFar", self.far + lift)
        self.marker("TrapRopeEnd", self.cabinet + self.up * self.cabinet_height)
        self.marker("Light_Loft", (self.lamp[0] + 0.25, self.lamp[1], self.lamp[2] - 0.05))
        for index, place in enumerate(((5.0, 9.45, 0), (9.6, 9.45, 0), (5.0, 12.5, 0), (6.9, 12.62, 0), (9.6, 12.55, 0)), 1):
            self.marker(f"Detour_{index}", place)
