from panda3d.core import Point3, Vec3

from game.combatant import Blow


class Archery:
    def __init__(self, camera, level, sight, hero):
        self.camera = camera
        self.level = level
        self.sight = sight
        self.hero = hero
        self.blow = Blow(45, 60, 180, tricky=True)
        self.range = 60.0
        self.bolt = hero.character.bolt
        self.bolt.speed, self.bolt.reach = 38.0, self.range

    def aim(self, targets):
        ahead = self.level.root.getRelativeVector(self.camera, Vec3(0, 1, 0))
        eyes = self.hero.player.eyes
        start = self.camera.getPos(self.level.root)
        start += ahead * max(0.0, (eyes - start).dot(ahead))
        end = self.sight.first_hit(start, start + ahead * self.range)
        _, place = self.nearest_target(start, end, targets)
        self.bolt.target = Point3(place or end)

    def advance(self, targets):
        if self.bolt.flown is None:
            return
        start, end = self.bolt.last_place, self.bolt.flight.getPos()
        stop = self.sight.first_hit(start, end)
        target, _ = self.nearest_target(start, stop, targets)
        if target:
            self.hero.attacked.add(target)
            target.receive(self.blow, self.hero)
        if target or stop != end:
            self.bolt.put_away()

    def nearest_target(self, start, end, targets):
        path = Vec3(end - start)
        length = path.getXy().lengthSquared()
        nearest, earliest, place = None, 2.0, None
        for target in targets:
            offset = Vec3(target.place - start)
            share = max(0.0, min(1.0, offset.getXy().dot(path.getXy()) / length)) if length else 0.0
            passing = start + path * share
            if share < earliest and (passing - target.place).getXy().length() < target.width and 0 < passing.z - target.place.z < target.height:
                nearest, earliest, place = target, share, passing
        return nearest, place
