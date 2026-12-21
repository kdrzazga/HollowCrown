from panda3d.core import Vec3

from game.explosion import Effect, Puff


class SmokeRoom:
    def __init__(self, x, y, starts, grows, ceiling=3.0):
        self.x, self.y = x, y
        self.starts, self.grows = starts, grows
        self.ceiling = ceiling
        self.lowest, self.highest = -1.0, 5.0
        self.margin = 0.5
        self.strength = 0.0

    @property
    def area(self):
        return (self.x[1] - self.x[0]) * (self.y[1] - self.y[0])

    @property
    def middle(self):
        return Vec3(sum(self.x) / 2, sum(self.y) / 2, 1.0)

    def open_at(self, time):
        if self.starts is None:
            self.starts = time

    def fill(self, time):
        if self.starts is not None:
            self.strength = max(0.0, min(1.0, (time - self.starts) / self.grows))

    def holds(self, place):
        return self.x[0] < place.x < self.x[1] and self.y[0] < place.y < self.y[1] and self.lowest < place.z < self.highest

    def spot(self, chance):
        (west, east), (south, north) = self.x, self.y
        return Vec3(chance.uniform(west + self.margin, east - self.margin), chance.uniform(south + self.margin, north - self.margin), chance.uniform(0.4, self.ceiling))


class SmokeCloud(Effect):
    def __init__(self, level, rooms):
        super().__init__(level, (0, 0, 0), "smoke", 41)
        self.rooms = rooms
        self.age = 0.0
        self.near = 9.0
        self.launches_at_once = 3
        self.shortest_life, self.longest_life = 3.5, 6.5
        self.puffs = [self.create_puff() for _ in range(130)]

    def create_puff(self):
        shade = self.chance.uniform(0.10, 0.19)
        return Puff(self.floating("smoke", False), (shade, shade, shade * 1.05, 0.55), (0, 0, 0), (0, 0, 0), (1.3, self.chance.uniform(2.6, 4.2)), 1.0, delay=-1.0)

    def thickness_at(self, place):
        return max((room.strength for room in self.rooms if room.holds(place)), default=0.0)

    def advance(self, dt, eyes):
        self.age += dt
        for room in self.rooms:
            room.fill(self.age)
        for puff in self.puffs:
            puff.advance(dt)
        self.feed(eyes)

    def feed(self, eyes):
        weights = [room.area * room.strength / (1 + (room.middle - eyes).length() / self.near) for room in self.rooms]
        fullest = sum(room.area / (1 + (room.middle - eyes).length() / self.near) for room in self.rooms)
        idle = [puff for puff in self.puffs if puff.finished]
        missing = int(len(self.puffs) * sum(weights) / fullest) - (len(self.puffs) - len(idle))
        for puff in idle[:max(0, min(missing, self.launches_at_once))]:
            room = self.chance.choices(self.rooms, weights)[0]
            drift = Vec3(self.chance.uniform(-0.15, 0.15), self.chance.uniform(-0.15, 0.15), self.chance.uniform(0.03, 0.16))
            puff.launch(room.spot(self.chance), drift, self.chance.uniform(self.shortest_life, self.longest_life))
