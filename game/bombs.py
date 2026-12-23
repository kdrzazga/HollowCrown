from pathlib import Path

from panda3d.core import Filename, Point3, Vec3

from game.archery import first_struck
from game.belt import BeltItem
from game.combatant import Blow
from game.explosion import Explosion
from game.usable import Usable


class FlyingBomb:
    def __init__(self, model, start, speed):
        self.model = model
        self.place, self.speed = Point3(start), Vec3(speed)
        self.weight, self.spin = 9.8, 420.0
        self.age, self.longest_flight = 0.0, 6.0
        self.model.setPos(self.place)

    @property
    def lost(self):
        return self.age > self.longest_flight

    def advance(self, dt):
        start = Point3(self.place)
        self.age += dt
        self.speed.z -= self.weight * dt
        self.place += self.speed * dt
        self.model.setPos(self.place)
        self.model.setP(self.model.getP() - self.spin * dt)
        return start, Point3(self.place)


class Bombs:
    def __init__(self, mission):
        self.mission = mission
        self.story = mission.app.story
        self.count = 0
        self.crossbow_shots = 3
        self.blow = Blow(45 * self.crossbow_shots, 5, 180, heavy=True)
        self.blast_radius = 4.5
        self.throwing_speed, self.lift = 13.0, 2.6
        self.throw_rest, self.since_throw = 0.8, 1.0
        self.effect_seconds = 8.0
        self.flying, self.explosions = [], []
        self.add(self.story.get("bombs", 0))

    def load_model(self):
        path = Path(__file__).resolve().parent / "resources" / "Bomb.glb"
        model = self.mission.app.loader.loadModel(Filename.fromOsSpecific(str(path)))
        model.reparentTo(self.mission.level.root)
        return model

    def add(self, count):
        self.count += count
        belt = self.mission.hero.belt
        if self.count and not belt.carries("bomb"):
            belt.add(BeltItem("bomb", "bomb.png", use=self.throw, count=lambda: self.count))

    def surrender(self):
        self.count = 0
        self.mission.hero.belt.remove("bomb")

    def throw(self):
        if not self.count or self.since_throw < self.throw_rest:
            return
        self.since_throw = 0.0
        self.count -= 1
        if not self.count:
            self.mission.hero.belt.remove("bomb")
        root = self.mission.level.root
        ahead = root.getRelativeVector(self.mission.app.camera, Vec3(0, 1, 0))
        eyes = self.mission.player.eyes
        model = self.load_model()
        self.mission.lighting.light(model, eyes)
        self.flying.append(FlyingBomb(model, eyes, ahead * self.throwing_speed + Vec3(0, 0, self.lift)))

    def advance(self, dt):
        for explosion in list(self.explosions):
            explosion.advance(dt)
            if explosion.age > self.effect_seconds:
                explosion.remove()
                self.explosions.remove(explosion)
        if self.mission.plot.holds_player:
            return
        self.since_throw += dt
        for bomb in list(self.flying):
            self.fly(bomb, dt)

    def fly(self, bomb, dt):
        start, end = bomb.advance(dt)
        stop = self.mission.battle.sight.first_hit(start, end)
        struck, place = first_struck(start, stop, self.mission.battle.targets)
        if not struck and stop == end and not bomb.lost:
            return
        bomb.model.removeNode()
        self.flying.remove(bomb)
        self.explode(Point3(place if struck else stop) - bomb.speed.normalized() * 0.15 + Vec3(0, 0, 0.2))

    def explode(self, center):
        mission = self.mission
        ground = mission.battle.sight.first_hit(center, center - Vec3(0, 0, 4))
        self.explosions.append(Explosion(mission.level, ground, mission.app.loader))
        hero = mission.hero
        for fighter in mission.battle.fighters:
            if fighter.exposed and self.reaches(center, fighter.place):
                hero.attacked.add(fighter)
                fighter.receive(self.blow, hero)
        if hero.alive and self.reaches(center, hero.place):
            hero.lose_health(self.blow.damage, hero)

    def reaches(self, center, place):
        chest = place + Vec3(0, 0, 0.95)
        return (chest - center).length() < self.blast_radius and self.mission.battle.sight.clear(center, chest)

    def bank(self):
        self.story["bombs"] = self.count

    def remove(self):
        for explosion in self.explosions:
            explosion.remove()
        for bomb in self.flying:
            bomb.model.removeNode()


class BombCache:
    def __init__(self, mission):
        self.mission = mission
        level = mission.level
        self.models = []
        for rest in level.markers("BombRest"):
            model = mission.bombs.load_model()
            model.setPos(rest.getPos(level.root))
            mission.lighting.light(model, model.getPos())
            self.models.append(model)
        self.usable = Usable(f"E     take the alchemic bombs ({len(self.models)})", level.marker("AlchemicBombs").getPos(level.root), self.take)
        self.usable.reach = 1.8

    def take(self):
        for model in self.models:
            model.removeNode()
        self.mission.bombs.add(len(self.models))
        key = self.mission.hero.belt.key_of("bomb")
        self.mission.tell(f"Alchemic bombs. Press {key} to throw one where you look, and stand well back.", 6.0)
