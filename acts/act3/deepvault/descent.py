from game.cast import GuardDog


class Descent:
    def __init__(self, mission):
        self.mission = mission
        self.mouth, self.lit_from = -8.0, -40.0
        self.black, self.thin_fog = 0.05, 0.005
        self.ambient, self.moon, self.fog_density = (0.24, 0.28, 0.38), (0.10, 0.12, 0.18), 0.012
        self.dogs = []
        self.waking_distance = 13.0
        self.begin_where_he_was()
        self.light()

    def begin_where_he_was(self):
        mission = self.mission
        if mission.app.story.get("descent_walked"):
            mission.player.place(mission.level.marker("Start_Mine"))
            mission.avatar.place()

    def settle_dogs(self):
        mission, battle = self.mission, self.mission.battle
        for marker in mission.level.markers("TorchDog"):
            battle.add_dog(GuardDog(mission.loader, mission.level.root), marker)
            self.dogs.append(battle.dogs[-1])

    def light(self):
        share = max(0.0, min(1.0, (self.mission.hero.place.x - self.lit_from) / (self.mouth - self.lit_from)))
        strength = self.black + (1 - self.black) * share
        lighting = self.mission.lighting
        lighting.ambient.node().setColor((*(strength * tone for tone in self.ambient), 1))
        lighting.moon.node().setColor((*(share * tone for tone in self.moon), 1))
        self.mission.fog.setExpDensity(self.thin_fog + (self.fog_density - self.thin_fog) * share)

    def advance(self):
        hero = self.mission.hero
        self.light()
        for dog in self.dogs:
            if dog.alive and not dog.loose and (dog.health < dog.full_health or dog.distance_to(hero.place) < self.waking_distance):
                dog.loose = True
        if hero.place.x > self.mouth:
            self.mission.app.story["descent_walked"] = True
