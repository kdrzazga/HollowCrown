from panda3d.core import Vec3

from game.conversation import Line
from game.cut_scene import CutScene, Shot
from game.plot import Plot
from game.talk import TalkPlot
from game.usable import Usable


class LaboratoryLines:
    def __init__(self):
        self.knight, self.priest, self.koobah = "Ser Aldren Vey", "Doorkeeper", "Koobah"
        self.pay, self.vouch, self.threaten, self.leave = "Pay 20 silver.", "Koobah, you know him?", "Open it, or I open you.", "Leave."

    def refusal(self):
        return [
            Line(self.priest, "The crypt is shut, my son. By order of the Synod, nobody goes down tonight.", "bless", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            Line(self.knight, "Somebody goes down every night. With carts.", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            Line(self.priest, "The dead must rest somewhere. The door stays shut.", "preach", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
        ]

    def paid(self):
        return [
            Line(self.priest, "Twenty. For the poor box, of course.", "give_mercy", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            Line(self.priest, "I saw nobody. Whatever you find down there, you never came through my door.", "bless", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
        ]

    def too_poor(self):
        return [Line(self.priest, "The poor box is hungry, my son. Twenty, or go in peace.", "preach", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3")]

    def vouched(self):
        return [
            Line(self.koobah, "Father. Who carries your dead down those stairs at night? And who keeps quiet about the ones still warm?", "talk", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            Line(self.priest, "Koobah. Keep your voice down.", "cower", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            Line(self.koobah, "Open the door, and the next cart goes where it always goes. Keep it shut, and it goes to the Duke's men.", "give_directions", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            Line(self.priest, "Go, then. All of you. And God forgive me.", "pray", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
        ]

    def threatened(self):
        return [
            Line(self.priest, "You wouldn't. Not here, not on holy ground.", "cower", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            Line(self.knight, "The key.", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            Line(self.priest, "Take it! Take it. The door is open.", "cower", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
        ]

    def walked_off(self):
        return [Line(self.priest, "Go in peace, my son. Far from here.", "bless", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3")]

    def hall(self):
        return [
            Line(self.knight, "Glass. Rows of it, and men inside. Sleeping, or something like it.", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            Line(self.knight, "That face. I know that face. I shave it every morning.", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            Line(self.knight, "Every one of them is me.", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
        ]

    def freed(self, number):
        words = (
            "Cold. Why is it so cold? Who... who are you?",
            "Your face. Why do you have my face?",
            "I remember a mother. A village by the sea. Were they real?",
            "Brother? Is that the word?",
            "My hands. These are my hands.",
            "They said I would be called. Is this the calling?",
            "I dreamt of a war I never fought.",
            "Don't put me back. Please, don't put me back.",
        )
        return words[(number - 1) % len(words)]


class CryptDoor(Usable):
    def __init__(self, mission, opened):
        super().__init__("The door is locked", mission.level.marker("CryptDoor").getPos(mission.level.root), self.open)
        self.mission = mission
        self.reach = 2.2
        self.opened = False
        self.half_angle = 70.0
        if opened:
            self.open()

    @property
    def prompt(self):
        return "E     break the door" if self.mission.hero.strong_arms else "The door is locked. The doorkeeper has the key"

    def in_reach(self, player, sight):
        return not self.opened and super().in_reach(player, sight)

    def take(self):
        if self.mission.hero.strong_arms:
            self.mission.experience.earn("Crypt door broken", 15)
            self.open()

    def open(self):
        if self.opened:
            return
        self.opened = True
        level = self.mission.level
        level.part("Solid_CryptDoor").hide()
        for solid in level.solids_of("Solid_CryptDoor"):
            solid.removeNode()


class Doorkeeper(TalkPlot):
    def __init__(self, mission, keeper, door):
        super().__init__(mission, keeper)
        self.keeper, self.door = keeper, door
        self.lines = LaboratoryLines()
        self.price = 20
        self.talking_distance = 3.0
        self.disarming = False
        self.after_talk = None
        self.usable = Usable("E     talk to the doorkeeper", keeper.place + Vec3(0, 0, 1.3), self.open_talk)
        self.usable.reach = 2.6
        if door.opened:
            self.usable.available = False
        else:
            keeper.appear()

    def perform(self):
        line = self.conversation.line
        if line and line.gesture and line.speaker == self.lines.priest:
            self.keeper.character.perform(line.gesture)

    @property
    def koobah_alive(self):
        return any(companion.can_carry_crossbow and companion.alive for companion in self.mission.support.companions)

    def advance(self, dt, intent):
        if self.keeper.present:
            self.keeper.advance(dt, self.mission.player.body.getPos())
        self.usable.available = self.usable.available and not self.door.opened
        self.stage(dt, intent)

    def open_talk(self):
        choices = [self.lines.pay, *([self.lines.vouch] if self.koobah_alive else []), self.lines.threaten, self.lines.leave]
        self.begin(self.lines.refusal(), choices)
        self.stage = self.decide

    def decide(self, dt, intent):
        choice = self.converse(dt, intent)
        if not choice:
            return
        purse = self.mission.purse
        if choice == self.lines.pay and purse.can_pay(self.price):
            purse.pay(self.price)
            self.reply(self.lines.paid(), self.let_in, "Doorkeeper bribed", 10)
        elif choice == self.lines.pay:
            self.reply(self.lines.too_poor(), self.wait)
        elif choice == self.lines.vouch:
            self.reply(self.lines.vouched(), self.let_in, "Koobah opened the crypt", 20)
        elif choice == self.lines.threaten:
            self.reply(self.lines.threatened(), self.flee, "Doorkeeper threatened", 5)
        else:
            self.reply(self.lines.walked_off(), self.wait)

    def reply(self, lines, after_talk, deed=None, points=0):
        if deed:
            self.mission.experience.earn(deed, points)
        self.begin(lines)
        self.after_talk = after_talk
        self.stage = self.finish

    def finish(self, dt, intent):
        self.converse(dt, intent)
        if self.conversation.finished:
            self.end_talk()
            self.stage = self.rest
            self.after_talk()

    def wait(self):
        self.usable.available = True

    def let_in(self):
        self.mission.app.story["crucible_door"] = "opened"
        self.door.open()
        self.keeper.leave()

    def flee(self):
        self.let_in()
        for warden in self.mission.lab_wardens:
            warden.alarmed = True
        self.mission.tell("The doorkeeper runs. Somewhere below, a bell rings.", 5.0)

    def remove(self):
        super().remove()
        self.keeper.remove()


class VatBrother:
    def __init__(self, mission, person, number):
        self.mission, self.person, self.number = mission, person, number
        self.freed = False
        self.since_freed = 0.0
        self.looked = False
        self.usable = Usable("E     drain the vat", person.place + Vec3(0, 0, 1.2), self.free)
        self.usable.reach = 1.9
        vat = person.character.vat
        vat.setPos(person.place)
        vat.setH(person.heading)
        mission.lighting.light(vat, person.place)

    def free(self):
        self.freed = True
        self.person.character.break_free()
        self.mission.experience.earn("Brothers freed ({})", 15)
        self.mission.tell(f"Brother: {LaboratoryLines().freed(self.number)}", 5.0)

    def advance(self, dt, hero):
        self.person.advance(dt, hero if self.freed else None)
        if self.freed:
            self.since_freed += dt
            if not self.looked and self.since_freed > 4.0:
                self.looked = True
                self.person.character.perform("look_at_hands")


class Laboratory(Plot):
    def __init__(self, mission, brothers, alchemists):
        self.mission = mission
        self.lines = LaboratoryLines()
        level, root = mission.level, mission.level.root
        self.brothers = [VatBrother(mission, person, number) for number, person in enumerate(brothers, 1)]
        self.alchemists = alchemists
        for person in [*brothers, *alchemists]:
            person.appear()
        self.empty_vats = [self.place_vat(brothers[0].character.load_model("Vat"), marker) for marker in level.markers("EmptyVat")]
        self.register_read, self.plate_read = False, False
        self.register = Usable("E     read the register", level.marker("CrucibleRegister").getPos(root), self.read_register)
        self.register.reach = 1.8
        self.plate = Usable("E     read the brass plate", level.marker("PrototypePlate").getPos(root), self.read_plate)
        self.plate.reach = 1.8
        self.hall_floor = level.marker("HallEntry").getZ(root)
        self.chapel_west = level.marker("CryptDoor").getX(root) + 0.2
        self.scene = self.create_hall_scene()
        self.done = False

    def place_vat(self, vat, marker):
        root = self.mission.level.root
        vat.reparentTo(root)
        vat.setPos(marker.getPos(root))
        vat.setH(marker.getH(root))
        self.mission.lighting.light(vat, marker.getPos(root))
        return vat

    @property
    def usables(self):
        return [self.register, self.plate, *(brother.usable for brother in self.brothers)]

    @property
    def freed(self):
        return sum(brother.freed for brother in self.brothers)

    @property
    def in_hall(self):
        place = self.mission.player.body.getPos()
        return place.z < self.hall_floor + 1.0 and place.y > -8.6

    def create_hall_scene(self):
        root = self.mission.level.root
        entry, view = (self.mission.level.marker(name).getPos(root) for name in ("HallEntry", "HallView"))
        brother = self.brothers[3].person.place
        aisle = Shot(entry + Vec3(1.0, -1.5, 2.2), view + Vec3(-8.0, 0, 1.4))
        close = Shot(brother + Vec3(1.4, 2.2, 1.6), brother + Vec3(0, 0, 1.5))
        rows = Shot(view + Vec3(4.0, 0.0, 2.6), view + Vec3(-14.0, 0, 1.0))
        return CutScene(self.mission, self.lines.hall(), [aisle, close, rows], {}, lambda: self.in_hall)

    def read_register(self):
        self.register_read = True
        story = self.mission.app.story
        story["crucible_truth"] = True
        self.mission.experience.earn("Crucible register read", 40)
        pages = [
            "Vessel C, the first casting. Saint's bone and ley-iron, with the memories of a dead Warden. Unstable. Released to the Order as Caelan Vey.",
            "Vessel A, the fourteenth casting. Released to the Order as Aldren Vey, with an elder brother to remember. Vessel C supplied the brother.",
            "Each vessel is given a mother, a village and a childhood. Each believes it. None has ever asked to see the village.",
            "Kill-runes fitted to all vessels. Vessel A: the word was spoken. No response recorded.",
            "Further vessels kept in the glass until the Synod calls for them.",
        ]
        self.mission.close("THE CRUCIBLE REGISTER", "Red leather, in the Synod's own hand.", pages, "Click or press E to close the register", self.after_register)

    def after_register(self):
        self.mission.hud.show()
        self.mission.tell("Aldren: Caelan was the first. I am the fourteenth. And the rest of me is still in the glass.", 7.0)

    def read_plate(self):
        self.plate_read = True
        self.mission.experience.earn("Prototype vat found", 10)
        self.mission.tell("The plate reads: VESSEL C. Unstable. Released to the Order of the Lantern.", 7.0)

    @property
    def tracker(self):
        if self.register_read:
            return f"Leave the Crucible     Brothers freed: {self.freed}/{len(self.brothers)}"
        if self.scene.finished:
            return f"Brothers freed: {self.freed}/{len(self.brothers)}"
        return ""

    def advance(self, dt, intent):
        hero = self.mission.player.body.getPos()
        for brother in self.brothers:
            brother.advance(dt, hero)
        hunted = self.mission.battle.hero_hunted
        for alchemist in self.alchemists:
            alchemist.advance(dt, hero)
            if hunted and not alchemist.character.gesture:
                alchemist.character.perform("cower")
        if self.register_read and not self.done and hero.z > -0.5 and hero.x < self.chapel_west - 1.0:
            self.leave_crucible()

    def leave_crucible(self):
        self.done = True
        story = self.mission.app.story
        story["brothers_freed"] = max(story.get("brothers_freed", 0), self.freed)
        lines = [
            "The register named Aldren the fourteenth vessel, and Caelan the first.",
            f"Brothers freed from the glass: {self.freed} of {len(self.brothers)}.",
        ]
        if self.plate_read:
            lines.append("The empty prototype vat bore Caelan's mark.")
        koobah = self.mission.road_companion.koobah
        if koobah and koobah.alive:
            lines.append("Koobah lives, and goes on with Aldren.")
        self.mission.complete("Under the Grand Cathedral, Aldren found what the Synod made him from.", lines)

    def remove(self):
        for brother in self.brothers:
            brother.person.remove()
        for alchemist in self.alchemists:
            alchemist.remove()
        for vat in self.empty_vats:
            vat.removeNode()
