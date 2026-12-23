import random
from pathlib import Path

from acts.act3.grey_capital.ash import AshLane
from acts.act3.grey_capital.farewell import Farewell, LeavingKoobah
from acts.act3.grey_capital.gunnar import DoomedKoobah, RoadMeeting, RottenShaft, StagedGunnar
from acts.act3.grey_capital.mercy_stock import MercyStock
from acts.act3.grey_capital.mine_gate import GateBars, GateGuard, MineGate
from acts.act3.grey_capital.patrol import Patrol
from acts.act3.grey_capital.poisoned_well import PoisonedWell
from acts.act3.grey_capital.poisoners import Poisoners
from acts.act3.grey_capital.shelter import Shelter
from acts.act3.grey_capital.the_dead import AshStatue, PetrifyingMan, WellScene
from game.bystander import Bystander
from game.cast import Churchman, CrownSoldier, Fisherwoman, GreyingSick, GuardDog, GunnarHollis, LanternWarden, RebelInformant, Townswoman
from game.field_mission import FieldMission
from game.laid_body import LaidBody
from game.plot import Storyline
from game.remark import Remark


class GreyCapital(FieldMission):
    def __init__(self, app):
        self.message = "The Synod has loosed the Greying in the capital, to drown the rebellion in ash. Deepvault, the first mine, lies beyond the Mine Gate."
        self.objectives = ["Cross the dying city.", "Get out by the Mine Gate, or find another way under the wall.", "Help the living, if there are any."]
        super().__init__(app, Path(__file__).resolve().parent / "GreyCapital.glb", self.message, self.objectives)

    def prepare_place(self):
        self.drowning_height = -14.0
        self.brings_koobah = False
        self.sky = 0.115, 0.120, 0.135, 1
        self.app.setBackgroundColor(*self.sky)
        self.fog.setColor(*self.sky[:3])
        self.fog.setExpDensity(0.020)
        self.hero.receive_crossbow()
        self.chance = random.Random(23)
        self.bars = GateBars(self.level)
        self.exit_x, self.lane_y = 87.0, -21.0
        self.used_lane, self.left_city, self.held_back = False, False, False
        self.lane_points, self.escape_points = 30, 40
        self.statues, self.bodies = self.raise_statues(), self.lay_bodies()

    def with_open_ways(self, work):
        return self.bars.without(lambda: super(GreyCapital, self).with_open_ways(work))

    def sick(self, stage):
        person = GreyingSick(self.loader, self.level.root)
        person.wardrobe.wear(face=self.chance.choice("1234"), shift=self.chance.choice(("linen", "ash grey", "brown")), stage=stage)
        return person

    def raise_statues(self):
        poses = ("cower", 0.5), ("beg", 0.45), ("petrify", 0.62), ("look_at_hands", 0.5), ("cough", 0.4)
        statues = []
        for number, marker in enumerate(self.level.markers("Statue")):
            statue = AshStatue(self.sick("statue"), marker, self.level, self.lighting)
            statue.stand(*poses[number % len(poses)])
            statues.append(statue)
        return statues

    def lay_bodies(self):
        poses, stages = ("laid_reaching", "laid_folded", "laid_straight"), ("half stone", "crusted", "half stone", "patches")
        return [LaidBody(self.sick(stages[number % 4]), poses[number % 3], marker, self.level, self.lighting) for number, marker in enumerate(self.level.markers("Dead"))]

    def post(self, character, marker, kind, health, **clothes):
        guard = kind(character, marker, self.level)
        self.battle.settle(guard, self.battle.rebels)
        guard.character.wardrobe.wear(**clothes)
        guard.full_health = guard.health = health
        return guard

    def create_enemies(self):
        level, root = self.level, self.level.root
        self.hero.attackers_at_once = 3
        for marker in level.markers("DeadDog"):
            self.battle.add_dog(GuardDog(self.loader, root), marker)
            self.battle.dogs[-1].lie_dead(False)
        self.gate_guards = [self.post(CrownSoldier(self.loader, root), level.marker(f"GateGuard_{number}"), GateGuard, 90.0, headgear="nasal helm", livery="crimson") for number in range(1, 6)]
        self.purgers = [self.post(CrownSoldier(self.loader, root), marker, Patrol, 80.0, headgear="nasal helm", livery="crimson") for marker in level.markers("Purge")]
        self.poison_wardens = [self.post(LanternWarden(self.loader, root), marker, Patrol, 110.0, headgear="lantern helm") for marker in level.markers("Poisoner")]

    def call_off_patrols(self):
        for guard in (*self.purgers, *self.poison_wardens):
            guard.call_off()
            self.battle.choices[guard] = None

    def person(self, character, marker, kind=Bystander):
        return kind(character, self.level.marker(marker), self.level, self.lighting)

    def create_plot(self):
        root = self.level.root
        freed = self.app.story.get("fisherwoman") == "freed"
        self.ash_lane = AshLane(self)
        self.poisoned_well = PoisonedWell(self)
        self.mercy = MercyStock(self)
        inquisitor = self.person(Churchman(self.loader, root), "Inquisitor")
        inquisitor.character.wardrobe.wear(hat="skullcap", rank="inquisitor")
        self.poisoners = Poisoners(self, self.poison_wardens, inquisitor, self.mercy)
        host = self.person(Fisherwoman(self.loader, root) if freed else Townswoman(self.loader, root), "Host")
        if not freed:
            host.character.wardrobe.wear(headgear="kerchief", layer="apron")
        survivors = [self.person(self.sick("patches"), f"Survivor_{number}") for number in range(1, 4)]
        self.shelter = Shelter(self, host, freed, survivors, self.mercy)
        self.gate = MineGate(self, self.gate_guards, self.bars, self.poisoners)
        self.well_scene = WellScene(self, self.person(self.sick("crusted"), "WellMan", PetrifyingMan))
        self.meeting = self.create_meeting()
        self.shaft = RottenShaft(self, self.meeting)
        return Storyline([*self.create_farewell(), self.well_scene, self.poisoners, self.shelter, self.gate, Remark(self, self.meeting.sighting(), self.meeting.sighted), self.meeting, self.shaft, Remark(self, self.shaft.remark(), self.shaft.noticed), self.poisoned_well])

    @property
    def koobah_look(self):
        return self.app.story.get("koobah_companion")

    def create_farewell(self):
        if not self.koobah_look:
            return []
        level = self.level
        door = level.marker("KoobahDoor").getPos(level.root)
        koobah = LeavingKoobah(RebelInformant(self.loader, level.root), level.marker("Koobah"), level, self.lighting, self.koobah_look, door)
        return [Farewell(self, koobah)]

    def create_meeting(self):
        level = self.level
        level.part("Decor_BrokenBoards").hide()
        koobah = None
        if self.koobah_look:
            koobah = DoomedKoobah(RebelInformant(self.loader, level.root), level.marker("KoobahDoomed"), level, self.lighting, self.koobah_look)
        gunnar = self.person(GunnarHollis(self.loader, level.root), "Gunnar", StagedGunnar)
        return RoadMeeting(self, gunnar, level.marker("Gunnar"), koobah)

    @property
    def gunnar_beaten(self):
        return self.meeting.fighter is not None and not self.meeting.fighter.alive

    def create_usables(self):
        return [self.poisoned_well.usable, *self.poisoners.usables, self.shelter.usable, *self.gate.usables]

    def advance_place(self, dt):
        self.ash_lane.advance(dt)
        place = self.hero.place
        if not self.used_lane and place.x > 62.8 and place.y < self.lane_y:
            self.used_lane = True
            self.experience.earn("Out by the tanners' lane", self.lane_points)
        if self.left_city or not self.hero.alive or place.x < self.exit_x:
            return
        if self.gunnar_beaten:
            self.leave_city()
        elif not self.held_back:
            self.held_back = True
            self.tell("Gunnar would follow him all the way to Deepvault. It ends here.", 5.0)

    def leave_city(self):
        self.left_city = True
        story = self.app.story
        self.experience.earn("Out of the dying city", self.escape_points)
        lines = []
        if self.shelter.given:
            story["mercy_given"] = True
            lines.append("Some of the sick in the shelter will see tomorrow.")
        elif self.mercy.doses:
            story["mercy_kept"] = True
            lines.append(f"Aldren still carries {self.mercy.words.lower().replace('mercy', 'Mercy')}.")
        if self.poisoners.well_covered:
            story["well_saved"] = True
            lines.append("One of the nine wells is clean.")
        if self.gate.persuaded:
            story["garrison"] = "persuaded"
            lines.append("The garrison smashed its barrels and went to help.")
        elif not self.gate.standing:
            story["garrison"] = "dead"
            lines.append("Nobody is left to hold the Mine Gate.")
        if self.shelter.rescued:
            story["fisherwoman_debt"] = "paid"
            lines.append("The fisherwoman of Saltgate paid her debt.")
        story["gunnar"] = "shaft" if self.shaft.broken else "slain"
        lines.append("Gunnar Hollis lies at the bottom of the old mine." if self.shaft.broken else "Gunnar Hollis died on the mine road, by Aldren's hand.")
        if story.pop("koobah_companion", None):
            story["koobah"] = "killed by Gunnar"
            lines.append("Koobah never got home. Aldren still owes him a promise.")
        self.complete("Behind Aldren the capital turns to stone. Ahead lies Deepvault, where the dead god's bones are.", lines)

    @property
    def tally(self):
        if self.hero.place.x > 62.8:
            if self.meeting.fighter and self.meeting.fighter.alive:
                return "Defeat Gunnar"
            return "Take the mine road"
        if self.bars.rising:
            return "Go through the Mine Gate"
        if self.poisoners.has_order and not self.gate.alarmed:
            return "Show the order to the captain of the gate"
        return "Find a way out of the city" if self.well_scene.finished else "Cross the city"

    def stop(self):
        for person in (*self.statues, *self.bodies):
            person.remove()
        super().stop()
