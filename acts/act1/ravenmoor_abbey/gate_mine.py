from panda3d.core import Vec3

from game.explosion import Explosion
from game.sight import CarefulSight
from game.sparks import Sparks


class GateMine:
    def __init__(self, level, marker, loader):
        self.level = level
        self.loader = loader
        self.place = marker.getPos(level.root)
        self.half_length, self.half_width, self.top = 2.0, 2.4, 3.4
        self.deadly_distance = 7.0
        self.fling_speed, self.fling_friction = 7.0, 3.5
        self.ready = True
        self.explosion = None
        self.flung = {}
        self.sparks = Sparks(level, self.place, 1.3, 1.95)

    def under(self, person):
        offset = person.place - self.place
        return abs(offset.x) < self.half_length and abs(offset.y) < self.half_width and offset.z < self.top

    def lies_between(self, start, end):
        path = end - start
        enters, leaves = 0.0, 1.0
        for begin, change, half in ((start.x - self.place.x, path.x, self.half_length), (start.y - self.place.y, path.y, self.half_width)):
            if abs(change) < 1e-6:
                if abs(begin) >= half:
                    return False
                continue
            near, far = sorted(((-half - begin) / change, (half - begin) / change))
            enters, leaves = max(enters, near), min(leaves, far)
        return enters < leaves

    def advance(self, dt, hero, company):
        self.sparks.advance(dt)
        stepped_on = any(person.alive and self.under(person) for person in (hero, *company))
        if stepped_on and self.ready:
            self.blow_up(hero, company)
        self.ready = not stepped_on
        for person, speed in self.flung.items():
            person.walker.move(speed * dt)
            self.flung[person] = speed * max(0.0, 1 - self.fling_friction * dt)
        if self.explosion:
            self.explosion.advance(dt)

    def blow_up(self, hero, company):
        self.clear_blast()
        self.explosion = Explosion(self.level, self.place, self.loader)
        self.flung |= {person: self.outwards(person) * self.fling_speed for person in company if self.kills(person)}
        for person in (hero, *company):
            if self.kills(person):
                person.lose_health(person.health, self)

    def kills(self, person):
        return person.alive and (person.place - self.place).length() < self.deadly_distance

    def outwards(self, person):
        way = Vec3(person.place - self.place)
        way.z = 0
        return way.normalized() if way.length() > 0.1 else Vec3(-1, 0, 0)

    def remove(self):
        self.clear_blast()
        self.sparks.remove()

    def clear_blast(self):
        if self.explosion:
            self.explosion.remove()
            self.explosion = None


class MinedSight(CarefulSight):
    def __init__(self, level, mine, fire):
        super().__init__(level)
        self.mine, self.fire = mine, fire

    def fits(self, start, end, tall, shoulders):
        dangerous = self.mine.lies_between(start, end) or self.fire.blaze.lies_between(start, end)
        return not dangerous and super().fits(start, end, tall, shoulders)
