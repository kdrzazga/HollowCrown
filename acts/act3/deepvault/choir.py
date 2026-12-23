from panda3d.core import BitMask32, CollisionCapsule, CollisionNode, Vec3

from game.conversation import Line
from TheChoir.choir import Choir

from acts.act3.deepvault.parley import Parley


class ChoirPresence:
    def __init__(self, app, marker, level, lighting):
        self.character = Choir(app.loader, level.root)
        self.actor = self.character.actor
        self.place, self.heading = marker.getPos(level.root), marker.getH(level.root)
        self.actor.setPos(self.place)
        self.actor.setH(self.heading + 180)
        self.silenced = False
        lighting.light(self.actor, self.place)
        node = CollisionNode("choir")
        node.addSolid(CollisionCapsule(0.8, 0, 0.35, 0.8, 0, 1.5, 1.8))
        node.setIntoCollideMask(level.people_mask)
        node.setFromCollideMask(BitMask32.allOff())
        self.obstacle = level.solids.attachNewNode(node)
        self.obstacle.setPos(self.place)

    def advance(self, dt, speaking):
        if self.silenced:
            return
        self.character.speaking = speaking
        self.character.advance(dt)

    def silence(self):
        self.silenced = True
        for voice in self.character.voices:
            voice.glow(0.0)

    def remove(self):
        for voice in self.character.voices:
            voice.character.actor.cleanup()


class ChoirTalk(Parley):
    def __init__(self, mission, presence):
        super().__init__(mission, presence, "E     speak to the Choir", presence.place + Vec3(0, 0.6, 1.2))
        self.name, self.knight = "The Choir", "Ser Aldren Vey"
        self.usable.reach = 3.0
        self.asked = set()

    @property
    def everyone_free(self):
        story = self.mission.app.story
        return story.get("caelan") == "alive" and story.get("brothers_freed", 0) >= 3

    def greeting(self):
        if not self.met:
            return [
                Line(self.name, "Closer. We are only people. Every hand that ever carried the iron, in one voice.", "talk", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
                Line(self.name, "They grew you to hold us. A vessel without a crack. We could put on a face and walk out into the sun. No plague, no war, no hunger.", "beg", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
                Line(self.knight, "And the man they grew?", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            ]
        return [Line(self.name, "We are listening. We have always been listening.", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3")]

    def answers(self):
        questions = {
            "Who are you?": self.origin(),
            "What happens to the Greying?": self.plague(),
        }
        replies = {question: (lines, lambda question=question: self.asked.add(question)) for question, lines in questions.items() if question not in self.asked}
        replies["Take me. Be one voice, and rule."] = (self.accepted(), lambda: self.mission.finale.choose("crown"))
        if self.everyone_free:
            replies["No throne. No hammer. Give yourself to everyone."] = (self.shared(), lambda: self.mission.finale.choose("nameless"))
        replies["Not yet."] = ([Line(self.name, "There is no hurry here.", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3")], None)
        return replies

    def origin(self):
        return [
            Line(self.name, "Everyone who ever carried the iron. Knights, thieves, a girl with one mended finger. When they died, the iron remembered them.", "talk", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            Line(self.name, "There was a god here once. It is only bones. The voices are yours.", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
        ]

    def plague(self):
        return [
            Line(self.name, "They ground our bones to dust and put them in the water. The Greying is iron without a voice, looking for one.", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            Line(self.name, "We can call it home. Or it can lose its strength with us. Either way it ends tonight.", "talk", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
        ]

    def accepted(self):
        return [
            Line(self.knight, "Will I still be there?", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            Line(self.name, "As one voice in a thousand. You will never be alone again. Come.", "beg", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
        ]

    def shared(self):
        return [
            Line(self.name, "To everyone? The fishwife and the Duke? They will quarrel inside us until the end of the world.", "talk", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            Line(self.knight, "I walked in here made of other people's memories, with brothers who were told what they were. Let them all answer for themselves.", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            Line(self.name, "In three hundred years nobody asked us for that. Yes.", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
        ]


class HeartVoice:
    def __init__(self, presence, place):
        self.character, self.place = presence.character, place


class HeartTalk(Parley):
    def __init__(self, mission, presence):
        place = mission.level.marker("Heart").getPos(mission.level.root)
        super().__init__(mission, HeartVoice(presence, place), "E     lay a hand on the heart", place)
        self.name, self.knight = "The Choir", "Ser Aldren Vey"

    @property
    def has_pickaxe(self):
        return self.mission.hero.belt.carries("pickaxe")

    def greeting(self):
        if not self.has_pickaxe:
            return [
                Line(self.knight, "Solid iron. A blade would only ring on it. This is work for a pickaxe.", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
                Line(self.name, "Somebody down here has carried one a long way.", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            ]
        return [
            Line(self.name, "One blow is enough. It was always enough. Every graft will die, and every cure, and every voice in here.", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            Line(self.name, "We won't stop you. We would like to be asked.", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
        ]

    def answers(self):
        if not self.has_pickaxe:
            return {"Step back.": ([Line(self.name, "We are not going anywhere.", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3")], None)}
        return {
            "Break the heart.": ([Line(self.knight, "Then I am asking. Rest now.", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3")], lambda: self.mission.finale.choose("breaking")),
            "Lower the pickaxe.": ([Line(self.name, "Thank you. Think as long as you like.", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3")], None),
        }
