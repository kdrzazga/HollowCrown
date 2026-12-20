from panda3d.core import Vec3

from game.explosion import Effect, Puff


class FireBolt(Effect):
    def __init__(self, level, start, target, seed):
        super().__init__(level, (0, 0, 0), "fire bolt", seed)
        self.target = Vec3(target)
        self.place = Vec3(start)
        self.gravity = 9.8
        self.flight_speed = 22.0
        self.flight_time = max(0.5, (self.target - self.place).length() / self.flight_speed)
        self.speed = (self.target - self.place) / self.flight_time + Vec3(0, 0, self.gravity * self.flight_time / 2)
        self.age = 0.0
        self.puff_interval, self.until_puff = 0.025, 0.0
        self.head = self.floating("bolt flame", True)
        self.head.setScale(0.45)
        self.head.setColorScale(1.0, 0.7, 0.3, 0.95)
        self.trail = [Puff(self.floating("trail", True), (1.0, 0.45, 0.12, 0.6), (0, 0, 0), (0, 0, 0), (0.35, 0.08), 1.0, delay=-1.0) for _ in range(24)]
        self.head.setPos(self.place)

    @property
    def landed(self):
        return self.age >= self.flight_time

    @property
    def finished(self):
        return self.landed and all(puff.finished for puff in self.trail)

    def advance(self, dt):
        if not self.landed:
            self.age += dt
            self.speed.z -= self.gravity * dt
            self.place += self.speed * dt
            self.head.setPos(self.target if self.landed else self.place)
            self.leave_trail(dt)
        else:
            self.head.hide()
        for puff in self.trail:
            puff.advance(dt)

    def leave_trail(self, dt):
        self.until_puff -= dt
        if self.until_puff > 0:
            return
        self.until_puff = self.puff_interval
        puff = next((puff for puff in self.trail if puff.finished), None)
        if puff:
            puff.launch(self.place, Vec3(0, 0, 0.4), 0.5)
