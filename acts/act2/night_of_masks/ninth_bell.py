from panda3d.core import Vec3

from game.cast import BrotherIlsen, CaelanVey, MaraVenn
from game.conversation import Line
from game.cut_scene import CutScene, Shot
from game.plot import Plot
from game.usable import Usable


class CaelanLines:
    def __init__(self):
        self.speaker, self.knight = "Caelan Vey", "Ser Aldren Vey"

    def spoken(self):
        return [
            Line(self.speaker, "Don't draw, little brother. You would only spoil the carpet.", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            Line(self.knight, "Caelan. You are the Ninth Bell?", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            Line(self.speaker, "I was the first they poured. I was awake when they carved the fourteenth. I moved one line of your kill-rune while the carver slept.", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            Line(self.knight, "There never was a mother. Or a village.", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            Line(self.speaker, "No. But I chose to be your brother. Nobody poured that into me.", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            Line(self.speaker, "Those names mean to loose the Greying in the capital. Go to Deepvault, to the first mine. What they built us for is waiting there.", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            Line(self.speaker, "I leave by the curtain, as I came. Run, Aldren.", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
        ]


class IlsenLines:
    def __init__(self):
        self.speaker, self.knight = "Brother Ilsen", "Ser Aldren Vey"

    def spoken(self):
        return [
            Line(self.speaker, "You breathe like a man who has just read his own death warrant, Ser Aldren.", "listen", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            Line(self.knight, "Ilsen. A blind man signs the letters of the Ninth Bell?", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            Line(self.speaker, "I had eyes when I carved for the Synod. Your graft was my last work. I cut the kill-rune one line short, and they took my eyes for being slow.", "read_runes", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            Line(self.knight, "You knew what I was, down there in the catacombs. You said nothing.", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            Line(self.speaker, "I wanted to hear what you would do before you knew. You let a fisherwoman go free. That told me enough.", "touch_graft", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            Line(self.speaker, "Those names mean to loose the Greying in the capital. Go to Deepvault, to the first mine. What they made you for is waiting there.", "warn", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            Line(self.speaker, "There is an old way behind the curtain, for a small man who needs no lamp. You must take the wide one. Go.", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
        ]


class MaraLines:
    def __init__(self):
        self.speaker, self.knight = "Ser Mara Venn", "Ser Aldren Vey"

    def spoken(self):
        return [
            Line(self.speaker, "Hands where I can see them, Vey. Good. Now you may turn round.", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            Line(self.knight, "Mara. You burned an abbey to be rid of me.", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            Line(self.speaker, "I burned an abbey because the Synod was watching. I am the Ninth Bell. Who do you think had the carver leave your kill-rune one line short?", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            Line(self.knight, "And everyone who died there?", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            Line(self.speaker, "I count them every night. I don't ask you to forgive it. I ask you to make it worth something.", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            Line(self.speaker, "Those names mean to loose the Greying in the capital. Go to Deepvault, to the first mine. What they made you for is waiting there.", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            Line(self.speaker, "I was never here. If we meet outside, I shall have to shoot at you. I shall try to miss.", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
        ]


class NinthBell:
    def __init__(self, story):
        if story.get("caelan") == "alive":
            self.key, self.person, self.lines = "caelan", CaelanVey, CaelanLines()
        elif story.get("fisherwoman") == "freed":
            self.key, self.person, self.lines = "ilsen", BrotherIlsen, IlsenLines()
        else:
            self.key, self.person, self.lines = "mara", MaraVenn, MaraLines()

    def create_scene(self, mission, ready):
        actor = mission.bystander(self.person(mission.loader, mission.level.root), "NinthBell")
        place = actor.place
        shots = [
            Shot(place + Vec3(3.4, -1.9, 1.75), place + Vec3(0, 0, 1.45)),
            Shot(place + Vec3(-2.6, -2.4, 2.1), place + Vec3(3.0, -0.4, 1.0)),
            Shot(place + Vec3(1.5, -0.7, 1.65), place + Vec3(0, 0, 1.5)),
            Shot(place + Vec3(-2.6, -2.4, 2.1), place + Vec3(3.0, -0.4, 1.0)),
            Shot(place + Vec3(1.5, -0.7, 1.65), place + Vec3(0, 0, 1.5)),
        ]
        return CutScene(mission, self.lines.spoken(), shots, {self.lines.speaker: actor}, ready)


class Roster(Plot):
    def __init__(self, mission, visit):
        self.mission, self.visit = mission, visit
        self.read, self.closed, self.done = False, False, False
        self.reading_points, self.meeting_points, self.unseen_points = 50, 30, 40
        self.usable = Usable("E     read the Synod's roster", mission.level.marker("Roster").getPos(mission.level.root), self.open_roster)
        self.usable.reach = 1.9
        self.bell = NinthBell(mission.app.story)
        self.scene = self.bell.create_scene(mission, lambda: self.closed)
        self.scene.after.append(self.remember_meeting)

    def open_roster(self):
        self.read = True
        self.mission.level.part("Decor_Study_Roster").hide()
        self.mission.app.story["synod_roster"] = True
        self.mission.experience.earn("The Synod's roster taken", self.reading_points)
        pages = [
            "Nine seats of the Synod. Beside each name, a sum paid by the Gilded Hand, twice a year, for thirty-one years.",
            "The same hand pays the Unbound for powder and boats. The columns are neatly balanced.",
            "The Duke of Corvain: keeper of the roster, and host to both sides.",
            "The last page is new. The capital: nine wells, and a date. It is four days from tonight.",
            "In the margin, in another ink: a small drawing of a bell, and the number nine.",
        ]
        self.mission.close("THE SYNOD'S ROSTER", "Red velvet, and heavier than it looks. Aldren puts it under his cloak.", pages, "Click or press E to close the roster", self.close_roster)

    def close_roster(self):
        self.closed = True
        self.mission.hud.show()

    def remember_meeting(self):
        self.mission.app.story["ninth_bell"] = self.bell.key
        self.mission.experience.earn("The Ninth Bell unmasked", self.meeting_points)
        self.mission.tell("Leave the palace: over the garden wall, or by the rear door.", 7.0)

    def advance(self, dt, intent):
        hero = self.mission.hero
        if self.scene.finished and not self.done and hero.alive and not self.mission.masquerade.on_the_grounds(hero.place):
            self.escape()

    def escape(self):
        self.done = True
        mission, story = self.mission, self.mission.app.story
        duke = "dead" if self.visit.entered and not self.visit.duke.alive else self.visit.fate
        story["duke"] = duke
        fates = {
            "dead": "The Duke of Corvain will host no more balls.",
            "bargained": "The Duke of Corvain gave up his key, and will deny it.",
            "robbed": "The Duke of Corvain is still patting his belt.",
            "untouched": "The Duke of Corvain has a broken door to explain.",
        }
        lines = ["The Synod's roster is in Aldren's hands.", f"The Ninth Bell is {self.bell.lines.speaker}.", fates[duke]]
        if not mission.masquerade.alarm_raised:
            mission.experience.earn("The palace never knew", self.unseen_points)
            lines.append("The alarm bell never rang.")
        koobah = mission.road_companion.koobah
        if (koobah and koobah.alive) or (mission.koobah_look and not koobah):
            lines.append("Koobah lives, and goes on with Aldren.")
        mission.complete("The Synod will loose the Greying in the capital. Act II ends here, and the road leads to Deepvault.", lines)
