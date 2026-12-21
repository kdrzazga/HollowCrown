import math


class MoorWreck:
    def __init__(self, part, marker):
        self.part, self.marker = part, marker
        self.wagon = -34.0, 18.0
        self.courier = -31.0, 14.2
        self.wheel_radius = 0.55

    def build(self):
        x, y = self.wagon
        wagon = self.part("Solid_Wagon")
        wagon.block((x, y, 0.45), (3.2, 1.6, 0.12), "planks")
        for side in (-0.76, 0.76):
            wagon.block((x, y + side, 0.57), (3.2, 0.08, 0.5), "planks")
        wagon.block((x - 1.3, y, 0), (0.3, 1.2, 0.45), "darkgreywood")
        wagon.block((x + 1.5, y, 0), (0.3, 0.5, 0.45), "darkgreywood")
        wagon.block((x - 0.8, y + 0.2, 0.57), (0.8, 0.8, 0.7), "crate")
        wreckage = self.part("Decor_WagonWreckage")
        for wheel_x, side in ((x - 1.1, -0.95), (x - 1.1, 0.95), (x + 1.1, 0.95)):
            self.build_wheel(wreckage, lambda aside, up, wheel_x=wheel_x, side=side: (wheel_x + aside, y + side, self.wheel_radius + 0.05 + up))
        self.build_wheel(wreckage, lambda aside, forward: (x + 2.6 + aside, y - 2.2 + forward, 0.07))
        wreckage.tube(((x + 1.6, y, 0.5), (x + 3.4, y - 0.7, 0.06)), 0.06, 6, "darkgreywood")
        wreckage.block((x + 1.5, y - 0.7, 1.07), (0.08, 0.08, 0.7), "iron")
        wreckage.block((x + 1.5, y - 0.7, 1.77), (0.24, 0.24, 0.3), "brass")
        case = self.part("Decor_CourierCase")
        case.block((self.courier[0] + 0.9, self.courier[1] + 0.9, 0), (0.5, 0.32, 0.2), "bookleather")
        case.block((self.courier[0] + 0.9, self.courier[1] + 0.9, 0.2), (0.3, 0.14, 0.07), "steel")
        blood = self.part("Decor_MoorBlood")
        for dx, dy, size in ((0, 0, 1.1), (0.7, -0.5, 0.5), (-0.8, 0.4, 0.6)):
            blood.block((self.courier[0] + dx, self.courier[1] + dy, 0), (size, size * 0.7, 0.012), "blood")
        self.part("Solid_Milestone").block((-22.0, 3.2, 0), (0.5, 0.35, 0.9), "stone")

    def build_wheel(self, part, place):
        turns = [2 * math.pi * step / 14 for step in range(14)]
        part.tube([place(math.cos(turn) * self.wheel_radius, math.sin(turn) * self.wheel_radius) for turn in turns], 0.045, 6, "darkgreywood", closed=True)
        for turn in turns[:7:2]:
            across = math.cos(turn) * self.wheel_radius, math.sin(turn) * self.wheel_radius
            part.tube((place(*across), place(-across[0], -across[1])), 0.03, 5, "darkgreywood")

    def place_markers(self):
        x, y = self.wagon
        self.marker("Light_Moor", (x + 1.5, y - 0.7, 1.9))
        self.marker("Courier", (*self.courier, 0), 40)
        for number, (dog_x, dog_y, heading) in enumerate(((-33.2, 15.6, -120), (-28.9, 15.9, 150), (-31.8, 11.9, 0)), 1):
            self.marker(f"MoorDog_{number}", (dog_x, dog_y, 0), heading)

    def ways(self):
        return [(-30.0, 8.0, 0), (-31.0, 12.5, 0), (-22.0, 9.0, 0), (-24.0, 16.0, 0), (-28.5, 18.5, 0), (-37.5, 14.0, 0), (-12.0, 9.0, 0)]
