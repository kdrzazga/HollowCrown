from panda3d.core import Vec3

from game.conversation import Line
from game.cut_scene import CutScene, Shot
from game.explosion import Explosion
from game.plot import Storyline


class ChamberScene(CutScene):
    def __init__(self, mission, lines, shots, people, ready):
        self.people = people
        super().__init__(mission, lines, shots, {}, ready)

    def perform(self):
        line = self.conversation.line
        person = self.people.get(line.speaker) if line else None
        if line and line.gesture and person:
            person.character.perform(line.gesture)


class ChamberShots:
    def __init__(self, mission):
        level = mission.level
        choir, heart = (level.marker(name).getPos(level.root) for name in ("Choir", "Heart"))
        self.wide = Shot(choir + Vec3(-10.0, -4.5, 3.2), heart + Vec3(0, 0, 2.0))
        self.choir = Shot(choir + Vec3(-4.4, -1.6, 1.9), choir + Vec3(0, 0, 1.3))
        self.face = Shot(choir + Vec3(-1.7, 0.5, 1.75), choir + Vec3(0, 0, 1.55))
        self.heart = Shot(heart + Vec3(-5.2, 3.6, 0.6), heart + Vec3(0, 0, 1.4))
        self.skull = Shot(heart + Vec3(-9.0, -3.0, 1.0), heart + Vec3(7.0, 0, 5.0))


class FirstWords(ChamberScene):
    def __init__(self, mission, people):
        shots = ChamberShots(mission)
        choir, knight, hero = "The Choir", "Ser Aldren Vey", mission.hero
        self.threshold = 77.5
        lines = [
            Line(knight, "Those are bones. All of it. The whole hill is bones.", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            Line(choir, "Aldren Vey. Vey, Aldren. The one with no name before sixteen. Come into the light.", "talk", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            Line(knight, "Who is speaking?", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            Line(choir, "Everyone. Every hand that ever carried the iron. We have watched over Varn for three hundred years, and nobody could hear us but you.", "talk", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            Line(choir, "They grew you to hold us. A vessel without a crack. We could put on a face and walk out into the sun. No plague, no war, no hunger.", "beg", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            Line(choir, "But others came for you as well. One wants to buy us, and one wants us broken. Hear them. Then choose.", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
        ]
        views = [shots.skull, shots.choir, shots.choir, shots.face, shots.heart, shots.wide]
        super().__init__(mission, lines, views, people, lambda: hero.alive and hero.place.x > self.threshold and hero.place.z < -5.0)


class Ending:
    def __init__(self, title, lines, message):
        self.title, self.lines, self.message = title, lines, message


class Endings:
    def __init__(self, bell):
        self.bell = bell
        self.narrator, self.choir = "", "The Choir"

    def crown(self):
        return Ending("The Crown of a Thousand Voices", [
            Line("Ser Aldren Vey", "It doesn't hurt. I thought it would hurt.", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            Line(self.choir, "We are Aldren. We are everyone. We are awake.", "beg", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            Line(self.choir, "There will be bread in the morning. There will be bread every morning. Nobody will ever have to choose again.", "talk", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
        ], "A living god rules Varn with perfect wisdom and justice, forever. There is no plague, no war and no hunger. And there is no more choice.")

    def breaking(self):
        return Ending("The Breaking", [
            Line(self.choir, "Oh. It is so quiet.", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            Line("Ser Aldren Vey", "The light under my skin is gone. I can hear my own breath. Only mine.", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            Line(self.bell, "Let them build something of their own, from nothing.", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
        ], "Every graft dies, and magic goes out like a lamp. Mercy and the Greying both lose their power. The Synod and the Hand have no tools left. A new dark age begins, and it belongs to no one.")

    def throne(self):
        return Ending("The Gilded Throne", [
            Line("Envoy of the Gilded Hand", "Sign here. And here. Thank you, Ser Aldren. That was history. It is mostly paper.", "bow", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            Line(self.choir, "We remember them. They were here before. They were always so polite.", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            Line("Ser Aldren Vey", "The plague ends. That was the price. I keep telling myself the price.", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
        ], "The plague ends, and the old order returns: a quiet, elegant tyranny with a human face. The streets are clean. Nobody asks who sweeps them.")

    def nameless(self):
        return Ending("The Nameless One", [
            Line("Caelan Vey", "What did you do? I can hear a woman counting fish. In Saltgate. She's furious.", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            Line(self.choir, "Good evening. Good evening. Who is this? Is anyone there? Yes. Everyone is.", "talk", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            Line("Ser Aldren Vey", "I had no name before sixteen. Now I have all of them. So does everybody.", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
        ], "Every person in Varn wakes with a voice in the god. They argue, they weep, they vote on the weather. It may be paradise. It may be something stranger.")


class Finale(Storyline):
    def __init__(self, mission, people, bell):
        super().__init__([])
        self.mission, self.people = mission, people
        self.endings = Endings(bell)
        self.explosion = None
        self.points = 100

    def choose(self, key):
        if self.plots:
            return
        ending = getattr(self.endings, key)()
        shots = ChamberShots(self.mission)
        views = {"crown": [shots.wide, shots.face, shots.skull], "breaking": [shots.heart, shots.choir, shots.wide], "throne": [shots.wide, shots.choir, shots.heart], "nameless": [shots.wide, shots.choir, shots.skull]}[key]
        {"crown": self.kindle, "breaking": self.shatter, "nameless": self.kindle}.get(key, lambda: None)()
        scene = ChamberScene(self.mission, ending.lines, views, self.people, lambda: True)
        scene.after.append(lambda: self.close(key, ending))
        self.plots.append(scene)

    def kindle(self):
        self.mission.shine_ley(3.0)

    def shatter(self):
        mission = self.mission
        level = mission.level
        self.explosion = Explosion(level, level.marker("Heart").getPos(level.root) - Vec3(0, 0, 1.4), mission.app.loader)
        level.part("Decor_Heart").hide()
        mission.shine_ley(0.0)
        mission.presence.silence()

    def advance(self, dt, intent):
        if self.explosion:
            self.explosion.advance(dt)
        super().advance(dt, intent)

    def close(self, key, ending):
        mission = self.mission
        mission.app.story["ending"] = key
        mission.experience.earn(f"Ending: {ending.title}", self.points)
        mission.complete(f"{ending.title}. {ending.message}", self.epilogue(key))

    def epilogue(self, key):
        story = self.mission.app.story
        lines = []
        if story.get("caelan") == "alive":
            lines.append({"nameless": "Caelan Vey answers to his brother's voice, and argues with it.", "crown": "Caelan Vey never knelt. The god let him be."}.get(key, "Caelan Vey went home to a brother nobody had written for him."))
        if story.get("fisherwoman") == "freed":
            lines.append("The fisherwoman of Saltgate mends nets, and tells the story better every year.")
        if story.get("mercy_given"):
            lines.append("Six people from a shelter in the capital named their children Aldren.")
        if story.get("garrison") == "persuaded":
            lines.append("The captain of the Mine Gate dug graves for a month, then planted trees.")
        if story.get("brothers_freed", 0):
            lines.append(f"Brothers freed from the Crucible: {story['brothers_freed']}. Each chose a name.")
        if story.get("koobah") == "killed by Gunnar":
            lines.append("On the mine road there is a grave with no rank on it, only a name: Koobah.")
        return lines or ["Nobody in Varn knows who went down into Deepvault. Someone did."]

    def remove(self):
        super().remove()
        if self.explosion:
            self.explosion.remove()
