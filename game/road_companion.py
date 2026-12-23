from panda3d.core import Vec3

from game.cast import RebelInformant
from game.companion import KoobahCompanion
from game.lent_crossbow import LentCrossbow


class RoadCompanion:
    def __init__(self, mission):
        self.mission = mission
        self.story = mission.app.story
        self.story_key = "koobah_companion"
        self.spots = Vec3(1.3, -0.8, 0), Vec3(-1.3, -0.8, 0), Vec3(0, -1.5, 0), Vec3(0, 1.5, 0)
        self.lent_crossbow = None

    @property
    def koobah(self):
        return next((ally for ally in self.mission.battle.allies if isinstance(ally, KoobahCompanion)), None)

    @property
    def usables(self):
        return self.lent_crossbow.usables if self.lent_crossbow else []

    def join(self):
        look = self.story.get(self.story_key)
        if not look:
            return
        level, battle = self.mission.level, self.mission.battle
        marker = level.root.attachNewNode("koobah-start")
        marker.setPos(self.free_spot())
        marker.setH(self.mission.hero.facing)
        koobah = KoobahCompanion(RebelInformant(self.mission.loader, level.root), marker, level)
        battle.add_ally(koobah)
        koobah.character.wardrobe.wear(**look)
        self.lent_crossbow = LentCrossbow(self.mission)

    def free_spot(self):
        hero, sight = self.mission.hero, self.mission.battle.sight
        turned = [hero.place + hero.actor.getQuat(self.mission.level.root).xform(spot) for spot in self.spots]
        return next((spot for spot in turned if sight.walkable(hero.place, spot, True)), hero.place)

    def advance(self):
        if self.lent_crossbow:
            self.lent_crossbow.advance()

    def remember(self):
        koobah = self.koobah
        if not koobah:
            return
        self.story.pop(self.story_key, None)
        if koobah.alive:
            self.story[self.story_key] = dict(koobah.character.wardrobe.worn)
