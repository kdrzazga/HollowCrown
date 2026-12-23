from panda3d.core import Vec3

from game.conversation import Line
from game.cut_scene import CutScene, Shot
from game.explosion import Explosion
from game.plot import Storyline

from acts.act3.deepvault.heart_blow import HeartBlow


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
        choir, heart, envoy, middle = (level.marker(name).getPos(level.root) for name in ("Choir", "Heart", "Envoy", "Crossroads"))
        self.choir = Shot(choir + Vec3(-1.6, 4.4, 1.9), choir + Vec3(0, 0, 1.3))
        self.face = Shot(choir + Vec3(0.5, 1.7, 1.75), choir + Vec3(0, 0, 1.55))
        self.choir_wide = Shot(choir + Vec3(-3.5, 8.5, 3.0), choir + Vec3(0, 0, 1.6))
        self.heart = Shot(heart + Vec3(-5.2, 3.6, 0.6), heart + Vec3(0, 0, 1.4))
        self.skull = Shot(heart + Vec3(-9.0, -3.0, 1.0), heart + Vec3(7.0, 0, 5.0))
        self.envoy = Shot(envoy + Vec3(1.3, -2.8, 1.7), envoy + Vec3(0, 0, 1.4))
        self.envoy_wide = Shot(envoy + Vec3(-3.0, -5.5, 2.4), envoy + Vec3(0, 0, 1.2))
        self.crossroads = Shot(middle + Vec3(-5.0, -2.2, 2.4), middle + Vec3(5.0, 0.8, 1.6))
        self.choir_door = Shot(middle + Vec3(-1.6, 3.6, 2.0), middle + Vec3(0, -7.0, 1.6))
        self.envoy_door = Shot(middle + Vec3(-1.6, -3.6, 2.0), middle + Vec3(0, 7.0, 1.6))
        self.heart_door = Shot(middle + Vec3(-3.5, 0.6, 1.9), middle + Vec3(8.0, 0, 1.6))


class FirstWords(ChamberScene):
    def __init__(self, mission):
        shots = ChamberShots(mission)
        voice, knight, hero = "The Choir", "Ser Aldren Vey", mission.hero
        self.threshold = 76.5
        lines = [
            Line(knight, "Those are bones. All of it. The whole hill is bones.", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            Line(voice, "Aldren Vey. The one with no name before sixteen. You found the crossroads.", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            Line(knight, "Who is speaking?", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            Line(voice, "Everyone who ever carried the iron. We have watched over Varn for three hundred years, and nobody could hear us but you. We wait behind the door of bone.", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            Line(voice, "Behind the door of brass sits a man who wants to buy us.", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            Line(voice, "And straight ahead is the heart. Somebody stands there who wants it broken. Hear us all. Then choose.", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
        ]
        views = [shots.crossroads, shots.crossroads, shots.crossroads, shots.choir_door, shots.envoy_door, shots.heart_door]
        super().__init__(mission, lines, views, {}, lambda: hero.alive and hero.place.x > self.threshold and hero.place.z < -5.0)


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
        views = {"crown": [shots.choir_wide, shots.face, shots.choir], "breaking": [shots.heart, shots.skull, shots.choir_wide], "throne": [shots.envoy, shots.choir_wide, shots.envoy_wide], "nameless": [shots.choir_wide, shots.choir, shots.skull]}[key]
        ready = lambda: True
        if key == "breaking":
            blow = HeartBlow(self.mission, self.shatter)
            self.plots.append(blow)
            ready = lambda: blow.finished
        elif key != "throne":
            self.kindle()
        scene = ChamberScene(self.mission, ending.lines, views, self.people, ready)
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
            lines.append("People from a shelter in the capital named their children Aldren.")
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
