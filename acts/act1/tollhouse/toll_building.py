from game.modelling.houses import House


class TollBuilding(House):
    def __init__(self, number, corner, meal):
        super().__init__(number, corner, 8, 10.5, 6.4, "north", 0, meal)
        self.partition = 6.6
        self.doorway = -2.0, -0.7
        self.desk = 2.4, 9.0
        self.desk_top = 0.95

    def build_room(self, part):
        super().build_room(part)
        half = self.width / 2 - self.wall
        near, far = self.partition - 0.08, self.partition + 0.08
        left, right = self.doorway
        for aside in ((-half, left), (right, half)):
            self.box(part, aside, (near, far), (0.03, self.ceiling), "limewash")
        self.box(part, self.doorway, (near, far), (2.15, self.ceiling), "limewash")
        self.build_desk(part)

    def build_desk(self, part):
        aside, deep = self.desk
        self.block(part, aside, deep, self.desk_top - 0.06, (1.3, 0.7, 0.06), "planks")
        for end in (-0.55, 0.55):
            self.block(part, aside + end, deep, 0.03, (0.10, 0.60, self.desk_top - 0.09), "planks")

    @property
    def ledger(self):
        return self.point(*self.desk, self.desk_top)

    def build_ledger(self, part):
        aside, deep = self.desk
        self.block(part, aside, deep, self.desk_top, (0.50, 0.34, 0.02), "bookleather")
        for side in (-0.12, 0.12):
            self.block(part, aside + side, deep, self.desk_top + 0.02, (0.22, 0.30, 0.035), "paper")

    def ways(self):
        middle = sum(self.doorway) / 2
        inside = (0, 1.1), (middle, 4.0), (middle, 5.6), (middle, 7.6), (1.5, 8.2)
        return [self.point(0, -0.9), *(self.point(aside, deep, 0.03) for aside, deep in inside)]
