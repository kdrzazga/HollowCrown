from panda3d.core import Vec3

from game.explosion import Puff
from game.smoke import SmokeCloud, SmokeRoom


class AshCloud(SmokeCloud):
    def create_puff(self):
        shade = self.chance.uniform(0.42, 0.56)
        return Puff(self.floating("ash", False), (shade, shade, shade * 1.06, 0.34), (0, 0, 0), (0, 0, 0), (1.0, self.chance.uniform(2.0, 3.2)), 1.0, delay=-1.0)


class AshSource:
    def __init__(self, place):
        self.place = place


class AshLane:
    def __init__(self, mission):
        self.mission = mission
        rooms = [SmokeRoom((20.0, 23.0), (-22.0, -15.0), 0.0, 0.1)] + [SmokeRoom((west, west + 11.0), (-25.0, -22.0), 0.0, 0.1) for west in (20.0, 31.0, 42.0, 52.0)]
        self.cloud = AshCloud(mission.level, rooms)
        self.damage, self.interval = 3.0, 1.2
        self.protection = 1.0, 0.5, 0.0
        self.since_breath = 0.0
        self.warned = False

    @property
    def harm(self):
        rank = self.mission.app.sheet.graft_rank("Ashward")
        return self.damage * self.protection[min(rank, len(self.protection) - 1)]

    def advance(self, dt):
        hero = self.mission.hero
        self.cloud.advance(dt, self.mission.player.eyes)
        if not hero.alive or not self.cloud.thickness_at(hero.place):
            self.since_breath = 0.0
            return
        if not self.warned:
            self.warned = True
            self.mission.tell("Ashward hums under Aldren's skin. The ash slides off him." if not self.harm else "The lane is full of Greying ash. Every breath burns. Don't stop here.", 6.0)
        self.since_breath += dt
        if self.since_breath > self.interval:
            self.since_breath = 0.0
            if self.harm:
                hero.lose_health(self.harm, AshSource(hero.place + Vec3(0, 0.5, 0)))
