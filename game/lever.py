from panda3d.core import Vec3


class Lever:
    def __init__(self, level, marker_name, handle_name):
        self.arm_reach = 0.30
        self.raised_angle, self.lowered_angle = -50.0, 55.0
        self.pull_time = 0.5
        self.pulled = False
        self.since_pull = 0.0
        marker = level.marker(marker_name)
        self.pivot = level.root.attachNewNode("lever")
        self.pivot.setPosHpr(marker.getPos(level.root), marker.getHpr(level.root))
        self.grip = level.root.getRelativePoint(self.pivot, Vec3(0, -self.arm_reach, 0))
        level.part(handle_name).wrtReparentTo(self.pivot)
        self.pivot.setP(self.raised_angle)

    @property
    def down(self):
        return self.since_pull >= self.pull_time

    def pull(self):
        self.pulled = True

    def advance(self, dt):
        if self.pulled and not self.down:
            self.since_pull += dt
            share = min(1.0, self.since_pull / self.pull_time)
            self.pivot.setP(self.raised_angle + (self.lowered_angle - self.raised_angle) * share * share * (3 - 2 * share))
