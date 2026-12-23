from panda3d.core import Point3, Vec3

from game.plot import Plot
from game.usable import Usable


class WellSickness:
    def __init__(self, place):
        self.place = place


class PoisonedWell(Plot):
    def __init__(self, mission):
        self.mission = mission
        self.sick = False
        self.loss, self.interval, self.since_loss = 1.0, 3.0, 0.0
        self.usable = Usable("E     drink from the well", Point3(12.0, 0.0, 1.0), self.drink)
        self.usable.reach = 2.3

    def drink(self):
        self.sick = True
        self.mission.tell("You got sick", 6.0)

    def cure(self):
        self.sick = False
        self.since_loss = 0.0
        self.usable.available = True

    def advance(self, dt, intent):
        hero = self.mission.hero
        if not self.sick or not hero.alive or self.mission.plot.holds_player:
            return
        self.since_loss += dt
        if self.since_loss >= self.interval:
            self.since_loss -= self.interval
            self.weaken(hero)

    def weaken(self, hero):
        if hero.invincible:
            return
        if hero.health > self.loss:
            hero.health -= self.loss
        else:
            hero.lose_health(self.loss, WellSickness(hero.place + Vec3(0, 0.5, 0)))
