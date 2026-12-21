from panda3d.core import Point3

from game.bystander import Bystander
from game.walker import Walker


class Follower(Bystander):
    def __init__(self, character, marker, level, lighting):
        super().__init__(character, marker, level, lighting)
        self.walker = None
        self.trail = []
        self.footprint_gap = 0.4
        self.footprint_reach = 0.35
        self.near, self.far = 1.7, 2.3
        self.falling_behind, self.caught_up = 3.4, 2.6
        self.running = False
        self.turn_pace = 9.0
        self.walking = False
        self.jump_reach = 1.4

    def set_out(self):
        self.walker = Walker(self.level, self.place, tall=True)
        self.walker.may_drop = True
        self.obstacle.stash()

    def remember(self, leader):
        if not self.trail or (leader - self.trail[-1]).length() > self.footprint_gap:
            self.trail.append(leader)

    def stay(self):
        self.walking = False
        self.move("idle")
        self.obstacle.unstash()

    def follow(self, dt, leader):
        self.remember(leader)
        while len(self.trail) > 1 and self.distance_to(self.trail[0]) < self.footprint_reach:
            self.trail.pop(0)
        self.drop_detours()
        self.jump_after(leader)
        behind = self.distance_to(leader)
        self.walking = behind > (self.near if self.walking else self.far) or abs(leader.z - self.place.z) > 1.0
        self.running = behind > (self.caught_up if self.running else self.falling_behind)
        if self.walking:
            self.move("run" if self.running else "walk")
        else:
            self.move("idle")
        self.advance(dt, self.trail[0] if self.walking else leader)

    def jump_after(self, leader):
        if not self.walker or self.walker.airborne:
            return
        rising = [footprint for footprint in self.trail if self.distance_to(footprint) < self.jump_reach and footprint.z - self.place.z > self.walker.step_height]
        if rising and abs(leader.z - self.place.z) < self.walker.jump_height + self.walker.step_height:
            self.walker.jump()

    def drop_detours(self):
        here = [index for index, footprint in enumerate(self.trail) if self.distance_to(footprint) < self.footprint_reach and abs(footprint.z - self.place.z) < 0.5]
        if here:
            self.trail = self.trail[here[-1]:]

    def advance(self, dt, watched=None):
        if self.walker and self.walking and watched is not None and abs(self.bearing(watched)) > 60:
            self.move("idle")
        before = Point3(self.place)
        super().advance(dt, watched)
        if self.walker:
            self.walker.body.setPos(before)
            self.walker.move(self.place - before)
            self.walker.fall(dt)
            self.place = self.walker.place
            self.actor.setPos(self.place)
            self.obstacle.setPos(self.place)

    def bearing(self, place):
        if self.distance_to(place) < 0.05:
            return 0.0
        return super().bearing(place)

    def remove(self):
        if self.walker:
            self.walker.remove()
        super().remove()
