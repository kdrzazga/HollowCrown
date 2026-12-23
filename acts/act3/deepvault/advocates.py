from acts.act2.night_of_masks.ninth_bell import NinthBell
from acts.act3.deepvault.parley import Parley
from game.conversation import Line


class EnvoyTalk(Parley):
    def __init__(self, mission, envoy):
        super().__init__(mission, envoy, "E     speak to the envoy of the Gilded Hand")
        self.name, self.knight = "Envoy of the Gilded Hand", "Ser Aldren Vey"

    def greeting(self):
        if self.met:
            return [Line(self.name, "The offer stands. Good offers do.", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3")]
        return [
            Line(self.name, "Ser Aldren. You have ruined the Synod's evening. My families are most grateful.", "bow", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            Line(self.knight, "You paid both sides for thirty years.", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            Line(self.name, "We paid for balance. Give us this mine, and by spring there is Mercy in every village, at a price a farmer can bear.", "offer_bargain", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
        ]

    def answers(self):
        return {
            "And what do the families want?": (self.price(), None),
            "Deepvault is yours.": ([Line(self.name, "You will find us very easy masters. Most people never notice us at all.", "bow", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3")], lambda: self.mission.finale.choose("throne")),
            "No.": ([Line(self.name, "A pity. Do look at the alternatives before you say it twice.", "refuse", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3")], None),
        }

    def price(self):
        return [
            Line(self.name, "Nothing you would miss. Quiet roads, quiet courts, a king who signs what he is given.", "weigh_price", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            Line(self.name, "We want nothing for ourselves, of course.", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3", lie=True),
        ]


class BellTalk(Parley):
    def __init__(self, mission, person, bell):
        super().__init__(mission, person, f"E     speak to {bell.lines.speaker}")
        self.key, self.name, self.knight = bell.key, bell.lines.speaker, "Ser Aldren Vey"

    @staticmethod
    def bell_of(story):
        return NinthBell(story)

    def greeting(self):
        if self.met:
            return [Line(self.name, "I'm still here. I'll be here after, too, if there is an after.", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3")]
        return {"caelan": self.caelan, "ilsen": self.ilsen, "mara": self.mara}[self.key]()

    def caelan(self):
        return [
            Line(self.name, "Little brother. I came down through the old workings. I tore my grafts out years ago, and I can still hear it hum.", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            Line(self.knight, "They told us we were brothers. It was a story, Caelan. They wrote it.", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            Line(self.name, "You carried me out of a burning church. Nobody wrote that.", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            Line(self.name, "Break it, Aldren. Whoever holds this thing holds everyone. Let them build something of their own, from nothing.", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
        ]

    def ilsen(self):
        return [
            Line(self.name, "I cut runes for this place before I ever saw it. Now I am here, and I still can't see it. That is almost funny.", "listen", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            Line(self.name, "I left your rune one line short so that one man could stand here and choose. I won't choose for you.", "touch_graft", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            Line(self.name, "But if you ask an old carver: break the stone. No one should own a thing like this.", "warn", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
        ]

    def mara(self):
        return [
            Line(self.name, "I said I would try to miss. I had no need to shoot at all. You took your time, Vey.", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            Line(self.name, "I have half a stone of this iron in my arms. When you break the heart, it dies, and perhaps I do. Break it anyway.", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            Line(self.knight, "You would trade your life for that?", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            Line(self.name, "I burned an abbey for less.", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
        ]

    def answers(self):
        thinking = {"I need to think.": ([Line(self.name, "Then think. It's the one thing they never wanted from you.", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3")], None)}
        if self.mission.hero.belt.carries("pickaxe"):
            return thinking
        return {"How do I break it?": (self.handing_over(), self.give_pickaxe), **thinking}

    def handing_over(self):
        words = {
            "caelan": "Not with a sword. Here. A miner's pickaxe, I found it in a dead man's hands. He won't mind.",
            "ilsen": "Feel this. A pickaxe. I leaned on it all the way down, like a crutch. It was made for this iron. Take it.",
            "mara": "Swords ring on it. I tried mine. So I brought this pickaxe. I haven't the arms left to swing it. You have.",
        }
        return [
            Line(self.name, words[self.key], mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            Line(self.knight, "It's heavy.", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            Line(self.name, "It should be. One blow, in the middle, where the light is.", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
        ]

    def give_pickaxe(self):
        self.mission.hero.receive_pickaxe()
        self.mission.tell("Aldren has a pickaxe. It can break the heart.", 6.0)
