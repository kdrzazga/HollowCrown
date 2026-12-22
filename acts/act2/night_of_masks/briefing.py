from panda3d.core import Vec3

from game.conversation import Line
from game.cut_scene import CutScene, Shot


class BriefingLines:
    def __init__(self, koobah_here):
        self.knight, self.thief, self.koobah = "Ser Aldren Vey", "Tessaly Ruhn", "Koobah"
        self.koobah_here = koobah_here

    def meeting(self):
        opening = [
            Line(self.thief, "There you are. That is the palace of the Duke of Corvain. Half the city is dancing in it, and the other half is paying for the candles.", "check_street", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            Line(self.knight, "The Crucible's register was signed by the Synod. No names. Only seals.", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            Line(self.thief, "The Duke keeps the names. A roster, in his study. Tonight he is far too busy being admired to sit on it.", "count_favours", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            Line(self.knight, "Then forge me an invitation.", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            Line(self.thief, "The Duke writes them himself, in a cipher. I can't forge that. All I have for you is a mask.", "shrug", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            Line(self.thief, "The gate guards count masks, not faces. It gets you into the forecourt. The front door wants the invitation too, so forget the front door.", "show_pass", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
        ]
        return [*opening, *(self.kitchen_porter() if self.koobah_here else self.nobody_inside()), *self.garden_wall()]

    def kitchen_porter(self):
        return [
            Line(self.koobah, "I carry wine for the kitchen tonight. Go round the palace, by the north side. When you come to the rear door, I lift the bar.", "give_directions", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            Line(self.koobah, "It opens on a short hall. Next door is the kitchen. Don't go in there. There is always a cook, and she has a voice like a bell.", "talk", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
        ]

    def nobody_inside(self):
        return [Line(self.thief, "The servants' door on the north side is barred from within, and I have nobody inside to lift the bar.", "shrug", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3")]

    def garden_wall(self):
        return [
            Line(self.thief, "Or climb the garden wall, on the south side. A wagon is parked against it, with a crate on top. The terrace doors stand open.", "check_street", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            Line(self.thief, "But no guest climbs a wall. If they see you among the hedges, the mask won't help you. On the terrace, you are a gentleman taking the air.", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            Line(self.thief, "Keep the mask on and your blade on your belt. The moment you forget either, the ball is over.", "show_pass", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
        ]

    def rear_door(self):
        return Line(self.koobah, "Koobah: Quick, inside! That door is the kitchen, so leave it be. And look at that wardrobe. Someone has scratched the floor in front of it.", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3")

    def steward(self):
        return Line("Steward", "Steward, behind the door: A fine mask, my lord. And your invitation? No invitation, no ball.", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3")

    def ballroom(self):
        return Line(self.knight, "Aldren: A hundred candles for every bed in the plague houses. Now, where does a Duke keep his secrets?", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3")

    def bedroom(self):
        return Line(self.knight, "Aldren: A bed for a king, and nobody has slept in it. Somebody uses that passage, though.", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3")


class Briefing(CutScene):
    def __init__(self, mission, tessaly, koobah):
        lines = BriefingLines(koobah is not None)
        meeting = lines.meeting()
        level = mission.level
        aldren = level.marker("ArrivalEnd").getPos(level.root)
        wide = Shot(aldren + Vec3(-2.6, -3.6, 2.2), tessaly.place + Vec3(8.0, 0.6, 1.8))
        on_thief = Shot(aldren + Vec3(0.4, 0.9, 1.75), tessaly.place + Vec3(0, 0, 1.45))
        on_aldren = Shot(tessaly.place + Vec3(0.9, -0.5, 1.75), aldren + Vec3(0, 0, 1.55))
        shots = {lines.thief: on_thief, lines.knight: on_aldren}
        actors = {lines.thief: tessaly}
        if koobah:
            actors[lines.koobah] = koobah
            shots[lines.koobah] = Shot(aldren + Vec3(0.2, -0.7, 1.75), koobah.place + Vec3(0, 0, 1.5))
        super().__init__(mission, meeting, [wide, *(shots[line.speaker] for line in meeting[1:])], actors, lambda: True, aldren)
