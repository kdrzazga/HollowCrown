import math


class DogCage:
    def __init__(self, level):
        self.reach = 1.5
        self.half_angle = 50.0
        self.raised_angle, self.lowered_angle = -50.0, 55.0
        self.pull_time = 0.5
        self.lift_height, self.lift_speed = 2.1, 0.8
        self.way_out_height = 1.1
        self.pulled = False
        self.since_pull = 0.0

        self.lever = level.root.attachNewNode("lever")
        self.lever.setPos(level.marker("Lever").getPos(level.root))
        level.part("Decor_LeverHandle").wrtReparentTo(self.lever)
        self.lever.setP(self.raised_angle)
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

    def in_reach(self, player):
        offset = self.lever.getPos() - player.body.getPos()
        if self.pulled or offset.getXy().length() > self.reach or not 0 < offset.z < 2 or offset.y < 0:
            return False
        wanted = math.degrees(math.atan2(-offset.x, offset.y))
        return abs((wanted - player.heading + 180) % 360 - 180) < self.half_angle

    def pull(self):
        self.pulled = True

    def advance(self, dt):
        if not self.pulled:
            return
        self.since_pull += dt
        share = min(1.0, self.since_pull / self.pull_time)
        self.lever.setP(self.raised_angle + (self.lowered_angle - self.raised_angle) * share * share * (3 - 2 * share))
        if share == 1.0 and self.bars.getZ() < self.lift_height:
            height = min(self.lift_height, self.bars.getZ() + self.lift_speed * dt)
            self.bars.setZ(height)
            self.bar_solids.setZ(height)
