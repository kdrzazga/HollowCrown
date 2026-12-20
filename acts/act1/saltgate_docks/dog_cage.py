from game.lever import Lever


class DogCage:
    def __init__(self, level):
        self.lift_height, self.lift_speed = 2.1, 0.8
        self.way_out_height = 1.1
        self.lever = Lever(level, "Lever", "Decor_LeverHandle")
        self.bars = level.root.attachNewNode("bars")
        level.part("Solid_AnnexBars").wrtReparentTo(self.bars)
        self.bar_solids = level.solids.attachNewNode("bars")
        level.solids_of("Solid_AnnexBars").reparentTo(self.bar_solids)

    @property
    def open(self):
        return self.bars.getZ() >= self.way_out_height

    def without_bars(self, work):
        self.bar_solids.stash()
        result = work()
        self.bar_solids.unstash()
        return result

    def advance(self, dt):
        self.lever.advance(dt)
        if self.lever.down and self.bars.getZ() < self.lift_height:
            height = min(self.lift_height, self.bars.getZ() + self.lift_speed * dt)
            self.bars.setZ(height)
            self.bar_solids.setZ(height)
