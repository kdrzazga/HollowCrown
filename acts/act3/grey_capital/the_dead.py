from game.bystander import Bystander
from game.cut_scene import CutScene, Shot
from game.conversation import Line
from panda3d.core import Vec3


class AshStatue(Bystander):
    def stand(self, gesture, share):
        character = self.character
        character.wardrobe.wear(stage="statue")
        character.lie(gesture)
        character.control(gesture).pose(int(character.last_frame(gesture) * share))
        self.obstacle.unstash()
        self.actor.show()
        self.actor.setPos(self.place)
        self.actor.setH(self.heading + 180)
        self.lighting.light(self.actor, self.place)


class PetrifyingMan(Bystander):
    def __init__(self, character, marker, level, lighting):
        super().__init__(character, marker, level, lighting)
        self.stone_frame = 94

    @property
    def turning(self):
        return self.character.gesture == "petrify"

    def advance(self, dt, watched=None):
        if self.character.turned_to_stone:
            return
        super().advance(dt, None if self.turning else watched)
        if self.turning and self.character.control("petrify").getFrame() >= self.stone_frame:
            self.character.wardrobe.wear(stage="statue")
            self.character.advance(0.0)

    def leave(self):
        if not self.turning and not self.character.turned_to_stone:
            self.character.perform("petrify")


class WellScene(CutScene):
    def __init__(self, mission, man):
        self.man_name, self.knight = "Man at the well", "Ser Aldren Vey"
        self.near = 9.0
        place = man.place
        lines = [
            Line(self.man_name, "Don't drink! Don't let them drink!", "cough", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            Line(self.man_name, "Churchmen came in the night with a cart. They said it was Mercy. They poured it in and blessed it.", "beg", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            Line(self.knight, "How many drank?", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            Line(self.man_name, "Everyone. My girls. I carried the bucket home myself.", "look_at_hands", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            Line(self.man_name, "Tell them. Tell them all. The Greying is in the well!", "petrify", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3", duration=5.0),
        ]
        close = Shot(place + Vec3(-2.2, -0.8, 1.7), place + Vec3(0, 0, 1.35))
        wide = Shot(place + Vec3(-4.6, -3.6, 2.3), place + Vec3(-0.8, 0, 1.0))
        super().__init__(mission, lines, [wide, close, wide, close, close], {self.man_name: man}, lambda: man.distance_to(mission.hero.place) < self.near and not mission.battle.hero_hunted)
        self.man = man
        man.appear()

    def advance(self, dt, intent):
        super().advance(dt, intent)
        if not self.holds_player:
            self.man.advance(dt, None if self.finished else self.mission.hero.place)
