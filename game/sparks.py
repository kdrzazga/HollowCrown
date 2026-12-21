from panda3d.core import Vec3

from game.explosion import Effect, Puff


class SparkBurst:
    def __init__(self, sparks, glow):
        self.sparks = sparks
        self.glow = glow

    @property
    def puffs(self):
        return [self.glow, *self.sparks]

    @property
    def finished(self):
        return all(puff.finished for puff in self.puffs)

    def flare(self, spot, inward, chance, direction):
        self.glow.launch(spot, Vec3(0, 0, 0), chance.uniform(0.18, 0.30))
        for spark in self.sparks:
            way = direction(0.15)
            way.y = inward * (0.4 + abs(way.y))
            spark.launch(spot, way * chance.uniform(1.2, 3.2), chance.uniform(0.45, 1.0))


class Sparks(Effect):
    def __init__(self, level, place, half_length, half_width):
        super().__init__(level, place, "sparks", 11)
        self.half_length, self.half_width = half_length, half_width
        self.lowest, self.highest = 0.15, 1.9
        self.shortest_pause, self.longest_pause = 0.25, 1.1
        self.sparks_in_burst = 8
        self.until_next = self.shortest_pause
        self.bursts = [self.create_burst() for _ in range(4)]

    def create_burst(self):
        return SparkBurst([self.create_spark() for _ in range(self.sparks_in_burst)], self.create_glow())

    def create_spark(self):
        color = self.chance.choice(((1.0, 0.90, 0.60, 1.0), (1.0, 0.70, 0.28, 1.0), (1.0, 0.52, 0.16, 1.0)))
        return Puff(self.floating("spark", True), color, Vec3(0, 0, 0), Vec3(0, 0, 0), (0.15, 0.05), 1.0, delay=-1.0, weight=7.0, drag=0.6)

    def create_glow(self):
        return Puff(self.floating("glow", True), (1.0, 0.72, 0.35, 0.9), Vec3(0, 0, 0), Vec3(0, 0, 0), (0.5, 1.1), 1.0, delay=-1.0)

    def advance(self, dt):
        self.until_next -= dt
        if self.until_next <= 0:
            self.until_next = self.chance.uniform(self.shortest_pause, self.longest_pause)
            self.crackle()
        for burst in self.bursts:
            for puff in burst.puffs:
                puff.advance(dt)

    def crackle(self):
        burst = next((burst for burst in self.bursts if burst.finished), None)
        if not burst:
            return
        side = self.chance.choice((-1, 1))
        along = self.chance.uniform(-self.half_length, self.half_length)
        spot = Vec3(along, side * self.half_width, self.chance.uniform(self.lowest, self.highest))
        burst.flare(spot, -side, self.chance, self.direction)
