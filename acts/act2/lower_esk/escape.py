from pathlib import Path

from panda3d.core import Filename, Point3

from game.conversation import Line
from game.talk import TalkPlot


class Guide:
    def __init__(self, person, places):
        self.person = person
        self.places = list(places)
        self.start = Point3(person.place)
        self.arrival, self.walking_angle = 0.25, 50.0

    @property
    def arrived(self):
        return not self.places

    def advance(self, dt):
        person, target = self.person, self.places[0]
        span, left = (target - self.start).getXy().length(), person.distance_to(target)
        if left < self.arrival:
            self.start = self.places.pop(0)
            person.place.z = self.start.z
            person.move("run" if self.places else "idle")
            return
        person.move("run" if abs(person.bearing(target)) < self.walking_angle else "idle")
        person.advance(dt, target)
        share = max(0.0, min(1.0, 1 - person.distance_to(target) / span)) if span else 1.0
        person.place.z = self.start.z + (target.z - self.start.z) * share
        person.actor.setPos(person.place)


class StonePassage:
    def __init__(self, level, loader):
        self.level = level
        self.name = "Solid_StonePassage"
        self.depth, self.pace, self.clear_depth = 2.7, 0.45, 1.9
        self.sunk, self.moving = 0.0, False
        path = Path(__file__).resolve().parents[3] / "game" / "resources" / "stone.wav"
        self.sound = loader.loadSfx(Filename.fromOsSpecific(str(path)))
        self.slab = level.part(self.name)
        self.slab.wrtReparentTo(level.root)
        self.height = self.slab.getZ()

    def open(self):
        self.moving = True
        self.sound.play()

    def advance(self, dt):
        if not self.moving:
            return
        before = self.sunk
        self.sunk = min(self.depth, self.sunk + self.pace * dt)
        self.slab.setZ(self.height - self.sunk)
        if before < self.clear_depth <= self.sunk:
            self.level.solids_of(self.name).stash()
        self.moving = self.sunk < self.depth

    def remove(self):
        self.sound.stop()


class EscapeLines:
    def __init__(self):
        self.monk, self.knight = "Brother Ilsen", "Ser Aldren Vey"
        self.question = "Is there another way out of the city?"
        self.agree, self.later = "Lead me through the catacombs.", "Not yet. I have things to finish here."

    def advice(self):
        return [
            Line(self.monk, "The gate has two Wardens. The catacombs have none.", "listen", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            Line(self.monk, "There is a door down there that no map shows. The first city built it, and it opens for a prayer, not for a key.", "offer_map", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            Line(self.monk, "I can take you there. But finish your business in Esk first. We will not come back this way.", "warn", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
        ]

    def agreed(self):
        return [
            Line(self.knight, "Then lead the way, Brother.", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            Line(self.monk, "Follow me down. In the dark, I see better than you do.", "touch_graft", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
        ]

    def postponed(self):
        return [Line(self.monk, "Then be quick. Wardens are patient, but the people at the gate die while you wait.", "warn", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3")]

    def prayer(self):
        return [
            Line(self.monk, "Here. Give me silence, child.", "read_runes", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            Line(self.monk, "Stone of the first city, hear a blind man's hand. You closed behind the dead. Open now before the living.", "read_runes", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            Line(self.monk, "Aperi, petra. Aperi, via. Lux in tenebris. Amen.", "read_runes", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
        ]


class Escape(TalkPlot):
    def __init__(self, mission, contact):
        super().__init__(mission, contact.partner)
        self.contact = contact
        self.lines = EscapeLines()
        self.points = 30
        self.talking_distance, self.listening_distance = 3.2, 7.0
        self.monk_speed = 1.15
        self.passage = StonePassage(mission.level, mission.app.loader)
        level = mission.level
        self.wall = level.marker("PassageWall").getPos(level.root)
        self.exit = level.marker("TunnelEnd").getPos(level.root)
        self.guide = None
        self.tracker = ""
        self.stair_foot = level.marker("MonkWalk_7").getPos(level.root)
        self.tumbling_pace, self.mourning_time, self.since_death = 2.0, 4.0, 0.0

    def offer(self):
        contact, lines = self.contact, self.lines
        contact.topics[lines.question] = lines.advice()
        contact.decisions[lines.question] = [lines.agree, lines.later]
        contact.replies.update({lines.agree: lines.agreed(), lines.later: lines.postponed()})
        contact.consequences[lines.agree] = self.agree
        contact.partings.add(lines.agree)

    def agree(self):
        self.stage = self.set_out

    def set_out(self, dt, intent):
        if self.contact.holds_player:
            return
        level = self.mission.level
        self.contact.usable.available = False
        self.contact.led = True
        self.partner.step_aside()
        self.partner.character.set_general_speed(self.monk_speed)
        self.mission.crowd.forget_host(self.partner)
        steps = sorted(level.markers("MonkWalk"), key=lambda marker: int(marker.getName().split("_")[-1]))
        self.guide = Guide(self.partner, [step.getPos(level.root) for step in steps])
        self.tracker = "Follow Ilsen"
        self.stage = self.lead

    def lead(self, dt, intent):
        self.guide.advance(dt)
        if self.guide.arrived:
            self.stage = self.await_aldren

    def await_aldren(self, dt, intent):
        hero = self.mission.hero
        near = (self.partner.place - hero.place).length() < self.listening_distance
        self.partner.advance(dt, hero.place if near else self.wall)
        if hero.alive and self.mission.player.grounded and (self.partner.place - hero.place).length() < self.talking_distance:
            self.begin(self.lines.prayer())
            self.stage = self.pray

    def pray(self, dt, intent):
        self.partner.advance(dt, self.wall)
        self.converse(dt, intent)
        if self.conversation.finished:
            self.end_talk()
            self.passage.open()
            self.mission.tell("Brother Ilsen: Go, and don't look back. The stone will close behind you, and I will tell them nothing.")
            self.tracker = "Enter the passage"
            self.stage = self.leave_city

    def leave_city(self, dt, intent):
        self.passage.advance(dt)
        hero = self.mission.hero
        self.partner.advance(dt, hero.place)
        if hero.alive and hero.place.z < self.exit.z + 1.5 and hero.place.x < self.exit.x:
            self.stage = self.rest
            self.finish()

    def lose_monk(self):
        if self.partner.character.dead:
            return
        self.contact.led = True
        self.contact.usable.available = False
        self.partner.step_aside()
        self.partner.character.die(from_behind=True)
        self.tracker = "Brother Ilsen is dead"
        self.mission.tell("The fire takes Brother Ilsen.", self.mourning_time)
        self.stage = self.mourn

    def mourn(self, dt, intent):
        self.tumble(dt)
        self.partner.advance(dt)
        self.since_death += dt
        if self.since_death > self.mourning_time and self.mission.hero.alive:
            self.stage = self.rest
            self.mission.fail("Brother Ilsen burned in the catacombs. No one else knows the prayer that opens the stone.", ["Keep Brother Ilsen away from the fire."])

    def tumble(self, dt):
        place, foot = self.partner.place, self.stair_foot
        height, distance = place.z - foot.z, self.partner.distance_to(foot)
        if height <= 0:
            return
        share = min(1.0, self.tumbling_pace * dt / distance) if distance else 1.0
        self.partner.place = place + (foot - place) * share

    def finish(self):
        mission = self.mission
        mission.app.story["esk_escape"] = "catacombs"
        mission.experience.earn("Escape through the catacombs", self.points)
        mission.complete("The old tunnel swallows Aldren's steps, and stone closes behind him. Gunnar and Mara still guard an empty city.", self.outcome())

    def outcome(self):
        story = self.mission.app.story
        papers = {"paid": "Tessaly has every paper, and the forty names.", "respected": "The forty names are ash. Nobody can use them for the next trial."}
        return [
            "The Archive's house in Esk only counted the dead. The orders came from the Great Archive.",
            papers.get(story.get("tessaly"), "The register of the dead is in Aldren's hands."),
            "The seals on the register point to the Grand Cathedral. The Great Archive lies beneath it.",
        ]

    def remove(self):
        super().remove()
        self.passage.remove()
