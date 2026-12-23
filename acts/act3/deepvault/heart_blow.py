from game.controls import Intent
from game.plot import Plot


class HeartBlow(Plot):
    def __init__(self, mission, struck):
        self.mission, self.struck = mission, struck
        self.finished = False
        self.waited, self.longest_wait = 0.0, 8.0
        self.heart = mission.level.marker("Heart").getPos(mission.level.root)

    @property
    def holds_player(self):
        return not self.finished

    @property
    def speaker_place(self):
        return self.heart

    def player_intent(self, intent):
        return Intent() if self.holds_player else intent

    def advance(self, dt, intent):
        if self.finished:
            return
        self.waited += dt
        hero = self.mission.hero
        character = hero.character
        if "hit" in character.open_windows and character.action == "axe_cut" or self.waited > self.longest_wait:
            self.finished = True
            self.struck()
        elif not character.action:
            if hero.blade == "pickaxe" and character.armed:
                character.perform("cut")
            else:
                hero.wield("pickaxe")
