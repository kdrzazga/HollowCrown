import random
from pathlib import Path

from panda3d.core import AmbientLight

from acts.act2.night_of_masks.briefing import Briefing, BriefingLines
from acts.act2.night_of_masks.chit_chat import Chat, ChatLines, ChitChat
from acts.act2.night_of_masks.citizens import Citizen, Citizens, Lane
from acts.act2.night_of_masks.duke import Bodyguard, Duke, DukesVisit, StudyDoorHandle
from acts.act2.night_of_masks.eavesdropping import Eavesdropping, SecretLines, SecretTalk
from acts.act2.night_of_masks.guards import GardenGuard, PalaceGuard
from acts.act2.night_of_masks.guests import Couple, Guests, Kitchen
from acts.act2.night_of_masks.masquerade import Masquerade
from acts.act2.night_of_masks.ninth_bell import Roster
from acts.act2.night_of_masks.palace_doors import BarredDoorHandle, DoorHandle, PalaceDoor, SwingingWardrobe
from game.bystander import Bystander
from game.cast import CrownSoldier, DukeOfCorvain, GildedHandEnvoy, LanternWarden, MaskedLady, MaskedLord, RebelInformant, SynodMember, TessalyRuhn, Townsman, Townswoman
from game.companion import KoobahCompanion
from game.field_mission import FieldMission
from game.plot import Storyline
from game.voice import Voice


class NightOfMasks(FieldMission):
    def __init__(self, app):
        self.message = "The Duke of Corvain holds a masked ball, and the names of the Synod lie in his study."
        self.objectives = ["Get into the ball: over the garden wall, or by the rear door.", "Wear the mask, and keep your weapons on your belt.", "Overhear three talks in the ballroom. Stand near the guests, but not beside them.", "Get the key from the Duke, or break the door of his study.", "Read the Synod's roster, and leave the palace alive."]
        super().__init__(app, Path(__file__).resolve().parent / "NightOfMasks.glb", self.message, self.objectives)
        if self.briefing:
            self.letter.hide()
            self.letter.open = False
            self.briefing.after.append(self.show_objectives)
        else:
            self.masquerade.receive_mask()

    def prepare_place(self):
        self.drowning_height = -4.0
        self.fog.setExpDensity(0.005)
        self.hero.receive_crossbow()
        self.koobah_look = self.app.story.get("koobah_companion")
        self.brings_koobah = False
        self.steward_heard = False
        self.koobah_inside, self.koobah_met = None, False
        self.koobah_fights = False
        self.wall_points, self.passage_points, self.unseen_points = 20, 30, 40
        self.used_passage, self.crossed_garden, self.inside_ball, self.seen_bedroom = False, False, False, False
        self.voice = Voice(self.app.loader)
        self.masquerade = Masquerade(self)
        self.light_rooms()
        self.level.part("Solid_WagonHull").hide()
        self.doors = {name: PalaceDoor(self.level, name) for name in ("Front", "Bedroom", "Study", "Service", "Kitchen", "Rear")}
        self.wardrobes = [SwingingWardrobe(self.level, 1, -75.0), SwingingWardrobe(self.level, 2, 75.0)]

    def light_rooms(self):
        glow = {
            "Ballroom": ((13.0, 9.6, 5.8, 1), 0.12), "Foyer": ((11.0, 8.0, 4.8, 1), 0.20), "Hall": ((8.0, 5.6, 3.2, 1), 0.22),
            "Bedroom": ((7.0, 4.9, 2.8, 1), 0.22), "Study": ((9.0, 6.0, 3.2, 1), 0.18), "Passage": ((2.2, 1.4, 0.7, 1), 1.5), "ShortHall": ((6.0, 4.0, 2.2, 1), 0.25), "Kitchen": ((8.0, 4.8, 2.2, 1), 0.22),
        }
        for room, (color, fading) in glow.items():
            lamps = [lantern for lantern in self.lighting.lanterns if lantern.getName().startswith(f"Light_{room}_")]
            for lamp in lamps:
                lamp.node().setColor(color)
                lamp.node().setAttenuation((1, 0, fading))
            for kind in ("Solid", "Decor"):
                for part in self.level.model.findAllMatches(f"**/{kind}_{room}_*/+GeomNode"):
                    part.clearLight()
                    for lamp in lamps:
                        part.setLight(lamp)
        gloom = self.lighting.create(AmbientLight("passage-gloom"), (0.02, 0.02, 0.025, 1))
        for part in self.level.model.findAllMatches("**/*_Passage_*/+GeomNode"):
            part.setLight(gloom)
            part.setLightOff(self.lighting.ambient)

    def with_open_ways(self, work):
        solids = [door.door_solids for name, door in self.doors.items() if name != "Front"]
        for solid in solids:
            solid.stash()
        result = super().with_open_ways(work)
        for solid in solids:
            solid.unstash()
        return result

    def create_enemies(self):
        level, root = self.level, self.level.root
        self.palace_guards, self.garden_guards = [], []
        for prefix in ("GateGuard", "HallGuard"):
            for marker in level.markers(prefix):
                self.palace_guards.append(self.post_guard(self.soldier(), marker, PalaceGuard))
        for marker in level.markers("BallGuard"):
            warden = self.post_guard(LanternWarden(self.loader, root), marker, PalaceGuard)
            warden.character.wardrobe.wear(headgear="lantern helm")
            warden.full_health = warden.health = 110.0
            self.palace_guards.append(warden)
        for marker in level.markers("GardenGuard"):
            self.garden_guards.append(self.post_guard(self.soldier(), marker, GardenGuard))
        self.invite_duke()

    def invite_duke(self):
        level, root = self.level, self.level.root
        host, *escort = (level.marker(f"DukeWaiting_{number}") for number in (1, 2, 3))
        character = DukeOfCorvain(self.loader, root)
        character.toggle_mask()
        self.duke = Duke(character, host, level, self.masquerade)
        self.battle.add_hunter(self.duke)
        self.bodyguards = [self.post_guard(self.soldier(), marker, Bodyguard) for marker in escort]
        self.palace_guards += [self.duke, *self.bodyguards]

    def soldier(self):
        return CrownSoldier(self.loader, self.level.root)

    def post_guard(self, character, marker, kind):
        guard = kind(character, marker, self.level, self.masquerade)
        self.battle.settle(guard, self.battle.rebels)
        if isinstance(character, CrownSoldier):
            character.wardrobe.wear(headgear="nasal helm", livery="crimson")
        return guard

    def bystander(self, character, marker):
        return Bystander(character, self.level.marker(marker), self.level, self.lighting)

    def disguised_koobah(self, marker):
        koobah = self.bystander(RebelInformant(self.loader, self.level.root), marker)
        koobah.character.wardrobe.wear(**self.koobah_look)
        return koobah

    def create_plot(self):
        root, chance = self.level.root, random.Random(19)
        self.lines = BriefingLines(bool(self.koobah_look))
        self.briefing = None
        if not self.app.story.get("masks_briefing_seen"):
            tessaly = self.bystander(TessalyRuhn(self.loader, root), "Tessaly")
            self.briefing = Briefing(self, tessaly, self.disguised_koobah("KoobahStreet") if self.koobah_look else None)
        if self.koobah_look:
            self.koobah_inside = self.disguised_koobah("KoobahInside")
        couples = []
        for number in range(1, len(self.level.markers("GuestLord")) + 1):
            lord = self.bystander(MaskedLord(self.loader, root), f"GuestLord_{number}")
            lady = self.bystander(MaskedLady(self.loader, root), f"GuestLady_{number}")
            for person in (lord, lady):
                person.character.wardrobe.wear_random(chance)
                if person.character.wardrobe.worn["mask"] == "unmasked":
                    person.character.wardrobe.wear(mask="sun")
            couples.append(Couple(lord, lady, chance))
        cooks = [Bystander(Townswoman(self.loader, root), marker, self.level, self.lighting) for marker in self.level.markers("Cook")]
        for cook, headgear in zip(cooks, ("linen cap", "kerchief")):
            cook.character.wardrobe.wear(headgear=headgear, layer="apron")
        self.masquerade.on_alarm += [self.open_every_way, self.call_koobah]
        self.wardrobes[1].on_push = self.leave_passage
        scenes = [self.briefing] if self.briefing else []
        self.chit_chat = ChitChat(self, self.chats(couples))
        schemers = Couple(self.bystander(GildedHandEnvoy(self.loader, root), "Envoy"), self.bystander(SynodMember(self.loader, root), "Synod"), chance, (("talk", "whisper"), ("weigh_price", "bless"), ("offer_bargain", "decree")))
        self.eavesdropping = Eavesdropping(self, self.secret_talks(couples, schemers))
        self.visit = DukesVisit(self, self.duke, self.bodyguards)
        self.roster = Roster(self, self.visit)
        return Storyline([*scenes, Guests([*couples, schemers], self), Kitchen(self, cooks), Citizens(self.citizens(chance), self.hero), self.chit_chat, self.eavesdropping, self.visit, self.roster, self.roster.scene])

    def chats(self, couples):
        lines = ChatLines()
        chats = []
        for couple, lord, lady in zip(couples, lines.lords(), lines.ladies()):
            chats += [Chat(couple, couple.people[0], *lord, lines.lord_parting()), Chat(couple, couple.people[1], *lady, lines.lady_parting())]
        return chats

    def secret_talks(self, couples, schemers):
        lines = SecretLines()
        return [
            SecretTalk(couples[3], "Overheard: the study key", "knows_study_key", "The Duke carries the key to his study on his belt.", lines.study_key()),
            SecretTalk(schemers, "Overheard: the Gilded Hand", "knows_gilded_hand", "The Gilded Hand arms both the Crown and the rebels, and the Synod signed for it.", lines.both_sides()),
            SecretTalk(couples[7], "Overheard: the Ninth Bell", "knows_ninth_bell", "Someone inside the Order signs letters as the Ninth Bell, and is here tonight.", lines.ninth_bell()),
        ]

    def citizens(self, chance):
        asides = 0.0, 4.6, 0.8, 5.0, 0.4, 4.2, 3.8
        people = []
        for number, aside in enumerate(asides):
            character = (Townsman, Townswoman)[number % 2](self.loader, self.level.root)
            character.wardrobe.wear_random(chance)
            people.append(Citizen(character, Lane(aside, aside < 2), number / len(asides), self.level, self.lighting))
        return people

    def create_usables(self):
        doors = self.doors
        return [
            DoorHandle(doors["Front"], "E     knock on the front door", self.knock),
            BarredDoorHandle(doors["Rear"], self.hero, "The rear door is barred from inside", doors["Rear"].open),
            DoorHandle(doors["Kitchen"], "E     open the kitchen door", doors["Kitchen"].open),
            DoorHandle(doors["Service"], "E     open the kitchen door", doors["Service"].open),
            DoorHandle(doors["Bedroom"], "E     open the door", doors["Bedroom"].open),
            StudyDoorHandle(self, doors["Study"], self.visit),
            self.roster.usable,
            *self.visit.usables,
            *(wardrobe.usable for wardrobe in self.wardrobes),
            *self.chit_chat.usables,
        ]

    def knock(self):
        if self.steward_heard:
            self.tell("Nobody answers.", 3.0)
            return
        self.steward_heard = True
        self.hear(self.lines.steward())

    def hear(self, line):
        self.voice.speak(line)
        self.tell(line.text, 7.0)

    def open_every_way(self):
        for name in ("Bedroom", "Service", "Kitchen"):
            if not self.doors[name].opened:
                self.doors[name].open()

    def call_koobah(self):
        inside = self.koobah_inside
        if not inside or not self.koobah_met:
            return
        inside.leave()
        marker = self.level.root.attachNewNode("koobah-fights")
        marker.setPos(inside.place)
        marker.setH(inside.heading)
        koobah = KoobahCompanion(RebelInformant(self.loader, self.level.root), marker, self.level)
        self.battle.add_ally(koobah)
        koobah.character.wardrobe.wear(**self.koobah_look)

    def leave_passage(self):
        self.used_passage = True
        self.experience.earn("Secret passage found", self.passage_points)

    def advance_place(self, dt):
        for door in self.doors.values():
            door.advance(dt)
        for wardrobe in self.wardrobes:
            wardrobe.advance(dt)
        if self.koobah_inside:
            self.koobah_inside.advance(dt, self.hero.place)
        if self.plot.holds_player:
            return
        self.meet_koobah()
        self.masquerade.advance()
        self.greet_at_rear_door()
        self.follow_progress()

    def meet_koobah(self):
        if not self.koobah_inside or self.koobah_met or self.masquerade.alarm_raised:
            return
        if not self.koobah_inside.present:
            self.koobah_inside.appear()
        place = self.hero.place
        self.koobah_met = 24.5 < place.x < 27.5 and 16.0 < place.y < 24.0

    def greet_at_rear_door(self):
        door = self.doors["Rear"]
        if door.opened or self.hero.place.y < 24.5 or not self.koobah_inside or self.masquerade.alarm_raised:
            return
        if self.hero.distance_to(self.level.marker("RearDoor").getPos(self.level.root)) < 2.6:
            self.koobah_met = True
            door.open()
            self.hear(self.lines.rear_door())

    def follow_progress(self):
        place = self.hero.place
        if self.masquerade.in_garden(place) and not self.crossed_garden:
            self.crossed_garden = True
            self.experience.earn("Over the garden wall", self.wall_points)
        if self.used_passage and not self.seen_bedroom and 2.0 < place.x < 11.0 and 16.0 < place.y < 24.0:
            self.seen_bedroom = True
            self.hear(self.lines.bedroom())
        if not self.inside_ball and 0.0 < place.x < 48.0 and 0.5 < place.y < 11.5:
            self.inside_ball = True
            if not self.masquerade.alarm_raised and not any(guard.alarmed for guard in self.garden_guards):
                self.experience.earn("Inside the ball, and nobody noticed", self.unseen_points)
                self.hear(self.lines.ballroom())

    def show_objectives(self):
        self.app.story["masks_briefing_seen"] = True
        self.masquerade.receive_mask()
        self.close("OBJECTIVES:", self.message, self.objectives, "Click or press E to begin", self.begin)

    @property
    def tally(self):
        if self.roster.scene.finished:
            return "Leave the palace"
        if self.roster.read:
            return ""
        if self.doors["Study"].opened:
            return "Read the Synod's roster"
        if not self.duke.has_key:
            return "Go to the Duke's study, behind the oak door in the hall"
        if self.masquerade.alarm_raised:
            return "The alarm is raised. The Duke has the study key" if self.visit.entered else "The alarm is raised"
        if not self.masquerade.masked and self.masquerade.on_the_grounds(self.hero.place):
            return "Put your mask on"
        if not self.inside_ball:
            return "Get into the ball"
        heard, talks = self.eavesdropping.overheard, len(self.eavesdropping.talks)
        return f"Talks overheard: {heard} of {talks}" if heard < talks else "Get the study key from the Duke" if self.visit.entered else "Wait for the Duke"

    def pause(self):
        super().pause()
        self.voice.pause()

    def resume(self):
        super().resume()
        self.voice.resume()

    def stop(self):
        self.voice.stop()
        self.masquerade.remove()
        if self.koobah_inside:
            self.koobah_inside.remove()
        super().stop()
