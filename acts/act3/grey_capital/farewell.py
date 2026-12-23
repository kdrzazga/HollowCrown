from panda3d.core import Vec3

from game.bystander import Bystander
from game.conversation import Line
from game.cut_scene import CutScene, Shot


class SickKoobah(Bystander):
    def __init__(self, character, marker, level, lighting, look):
        super().__init__(character, marker, level, lighting)
        character.wardrobe.wear(**look)
        self.grey_skin = 0.50, 0.62, 0.80, 1
        for hands in character.actor.findAllMatches("**/Townsman_BodySkin*"):
            hands.setColorScale(*self.grey_skin)


class LeavingKoobah(SickKoobah):
    def __init__(self, character, marker, level, lighting, look, door):
        super().__init__(character, marker, level, lighting, look)
        self.door = door
        self.leaving = False
        self.at_door, self.longest_walk, self.walked = 0.5, 9.0, 0.0

    def leave(self):
        self.leaving = True
        self.step_aside()

    def walk_away(self, dt):
        if not self.leaving or not self.present:
            return
        self.walked += dt
        if self.distance_to(self.door) < self.at_door or self.walked > self.longest_walk:
            super().leave()
            return
        self.move("walk")
        self.advance(dt, self.door)


class Farewell(CutScene):
    def __init__(self, mission, koobah):
        self.friend, self.knight = "Koobah", "Ser Aldren Vey"
        self.koobah = koobah
        lines = [
            Line(self.friend, "This is as far as I go, Warden.", "talk", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            Line(self.knight, "The gate is on the other side of the city. I need you there.", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            Line(self.friend, "You need somebody who can hold a knife. Look at my hand.", "beg", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            Line(self.knight, "The Greying. Since when?", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            Line(self.friend, "Since this morning. I drank from a bucket, like everyone. By tonight I won't feel the fingers.", "cough", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            Line(self.knight, "Listen to me. It starts in Deepvault, and I am one road away from it. I am close, Koobah. I will end this. Stay alive until I do.", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            Line(self.friend, "You're a bad liar. But you've kept every promise so far.", "talk", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            Line(self.friend, "There's a cellar behind that door. It comes out on the mine road. I'd rather sit under the sky than in here.", "give_directions", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            Line(self.friend, "If you come that way, mind the old shaft beside the road. The boards hold me. They wouldn't hold a horse.", "talk", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
        ]
        place = koobah.place
        both = Shot(place + Vec3(-3.7, -3.1, 1.8), place + Vec3(-0.6, -0.1, 1.2))
        face = Shot(place + Vec3(-1.5, -1.1, 1.6), place + Vec3(0, 0, 1.40))
        hand = Shot(place + Vec3(-1.3, -0.5, 1.45), place + Vec3(-0.2, 0, 1.10))
        super().__init__(mission, lines, [face, both, hand, hand, face, both, face, face, face], {self.friend: koobah}, lambda: True)

    def advance(self, dt, intent):
        super().advance(dt, intent)
        if self.finished:
            self.koobah.walk_away(dt)
