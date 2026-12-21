from game.modelling.houses import House


class OpenHouse(House):
    def __init__(self, number, x, front, back, height, facade, meal):
        super().__init__(number, (x[0], front), x[1] - x[0], 8.0, height, "north", 0, meal)
        self.x, self.back = x, back
        self.facade = facade
        self.shelf_top, self.crate_top = 1.50, 1.33

    def build(self, part):
        shell = part(f"Solid_OpenHouse_{self.number}")
        self.build_shell(shell)
        shell.box(self.x, (self.origin[1] + self.depth, self.back), (0, self.height), self.facade)
        self.build_room(part(f"Solid_Room_{self.number}"))
        self.build_doorway(part(f"Decor_Doorway_{self.number}"))

    def build_doorway(self, part):
        for aside in ((-0.72, -0.60), (0.60, 0.72)):
            self.box(part, aside, (-0.05, 0.0), (0, 2.27), "darkgreywood")
        self.box(part, (-0.72, 0.72), (-0.05, 0.0), (2.15, 2.27), "darkgreywood")
        self.box(part, (-0.70, -0.63), (0.33, 1.51), (0.035, 2.14), "planks")
        for height in (0.35, 1.75):
            self.box(part, (-0.72, -0.61), (0.33, 1.27), (height, height + 0.08), "iron")

    def servings(self):
        half = self.width / 2 - self.wall
        aside, deep = self.table
        shelf, crates = -self.mirror * (half - 0.30), self.mirror * (half - 0.55)
        places = [
            (aside - 0.45, deep - 0.05, self.table_top), (aside + 0.10, deep + 0.10, self.table_top), (aside + 0.52, deep - 0.12, self.table_top),
            (shelf, 1.15, self.shelf_top), (shelf, 1.60, self.shelf_top), (shelf, 2.05, self.shelf_top),
            (crates, 0.90, self.crate_top),
        ]
        return [(kind, self.point(*place)) for kind, place in zip(self.meal, places)]
