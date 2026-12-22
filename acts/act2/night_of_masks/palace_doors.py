from panda3d.core import Vec3

from game.houses import Door
from game.usable import Usable


class PalaceDoor(Door):
    def __init__(self, level, name):
        super().__init__(level, level.marker(f"PalaceDoor_{name}"))
        self.name = name
        self.middle = level.marker(f"PalaceDoor_{name}").getPos(level.root) + Vec3(0, 0, 1.1)


class DoorHandle(Usable):
    def __init__(self, door, text, use):
        super().__init__(text, door.middle, use)
        self.door = door
        self.reach, self.half_angle = 1.7, 60.0

    def in_reach(self, player, sight):
        offset = self.place - player.body.getPos()
        near = offset.getXy().length() < self.reach and self.lowest < offset.z < self.highest
        return near and not self.door.opened and abs(self.turn_towards(player, offset)) < self.half_angle

    def take(self):
        self.use()


class BarredDoorHandle(DoorHandle):
    def __init__(self, door, hero, barred_text, broken_open):
        super().__init__(door, barred_text, broken_open)
        self.hero = hero
        self.inside = False

    def in_reach(self, player, sight):
        self.inside = player.body.getY() < self.door.middle.y
        return super().in_reach(player, sight)

    @property
    def prompt(self):
        if self.inside:
            return "E     lift the bar"
        return "E     break the door" if self.hero.strong_arms else self.text

    def take(self):
        if self.inside or self.hero.strong_arms:
            self.use()


class SwingingWardrobe:
    def __init__(self, level, number, opened_angle):
        marker = level.marker(f"Wardrobe_{number}")
        self.opened_angle = opened_angle
        self.swing_speed = 38.0
        self.angle, self.pushed = 0.0, False
        self.pivots = [parent.attachNewNode("wardrobe-pivot") for parent in (level.root, level.solids)]
        for pivot in self.pivots:
            pivot.setPos(level.root, marker.getPos(level.root))
        level.part(f"Solid_Wardrobe_{number}").wrtReparentTo(self.pivots[0])
        level.solids_of(f"Solid_Wardrobe_{number}").wrtReparentTo(self.pivots[1])
        self.usable = WardrobeEnd(self, level.marker(f"WardrobeHandle_{number}").getPos(level.root))
        self.on_push = None

    def push(self):
        self.pushed = True
        if self.on_push:
            self.on_push()

    def advance(self, dt):
        if not self.pushed or self.angle == self.opened_angle:
            return
        step = self.swing_speed * dt
        self.angle += max(-step, min(step, self.opened_angle - self.angle))
        for pivot in self.pivots:
            pivot.setH(self.angle)


class WardrobeEnd(Usable):
    def __init__(self, wardrobe, place):
        super().__init__("E     push this end of the wardrobe", place, wardrobe.push)
        self.reach, self.half_angle = 1.7, 55.0

    def in_reach(self, player, sight):
        offset = self.place - player.body.getPos()
        near = offset.getXy().length() < self.reach and self.lowest < offset.z < self.highest
        return self.available and near and abs(self.turn_towards(player, offset)) < self.half_angle
