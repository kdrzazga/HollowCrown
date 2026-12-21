import random
from pathlib import Path

from panda3d.core import Vec3

from acts.act1.ravenmoor_abbey.abbey_fire import AbbeyFire
from acts.act1.ravenmoor_abbey.assault import Assault
from acts.act1.ravenmoor_abbey.fire_setter import FireSetter
from acts.act1.ravenmoor_abbey.gate_mine import GateMine, MinedSight
from acts.act1.ravenmoor_abbey.infirmary import Infirmary, Patient, Resident
from acts.act1.ravenmoor_abbey.reunion import Reunion
from acts.act1.ravenmoor_abbey.worship import Worship
from game.ally import Ally
from game.battle import Battle
from game.bystander import Bystander
from game.cast import CaelanVey, Churchman, CrownSoldier, GreyingSick, GuardDog, LanternWarden, MaraVenn, Townsman, Townswoman, UnboundRebel
from game.conversation import Line
from game.field_mission import FieldMission
from game.follower import Follower
from game.houses import Door
from game.laid_body import LaidBody
from game.plot import Storyline
from game.pockets import Pockets
from game.remark import Remark
from game.usable import Usable


class RavenmoorAbbey(FieldMission):
    def __init__(self, app):
        super().__init__(
            app,
            Path(__file__).resolve().parent / "RavenmoorAbbey.glb",
            "The Unbound hide in Ravenmoor Abbey. The Order wants their leader dead.",
            ["Find the leader of the Unbound.", "Kill him."],
        )

    def prepare_place(self):
        self.drowning_height = -6.0
        self.noticing_distance = 14.0
        self.hero.receive_crossbow()
        self.mine = GateMine(self.level, self.level.marker("Mine"), self.app.loader)
        self.fire = AbbeyFire(self.level)
        self.victims = [
            self.lay("Victim_1", "laid_folded", face="1", stage="half stone", shift="linen"),
            self.lay("Victim_2", "laid_reaching", face="3", stage="half stone", shift="brown"),
            self.lay("Victim_3", "laid_straight", face="4", stage="half stone", shift="ash grey"),
        ]

    def lay(self, marker, pose, **clothes):
        person = GreyingSick(self.loader, self.level.root)
        person.wardrobe.wear(**clothes)
        return LaidBody(person, pose, self.level.marker(marker), self.level, self.lighting)

    def create_battle(self):
        return Battle(self.level, self.lighting, MinedSight(self.level, self.mine, self.fire), self.hero)

    def create_enemies(self):
        for marker in self.level.markers("AbbeyRebel"):
            self.battle.add_rebel(UnboundRebel(self.loader, self.level.root), marker)
        self.road_rebels = [self.add_road_rebel(number) for number in range(1, 4)]
        for marker in self.level.markers("AbbeyDog"):
            self.battle.add_rebel_dog(GuardDog(self.loader, self.level.root), marker)
        self.warden = self.add_ally(LanternWarden, "Warden", face="1", headgear="lantern helm")
        self.soldiers = [
            self.add_ally(CrownSoldier, "Soldier_1", face="2", headgear="nasal helm", livery="crimson"),
            self.add_ally(CrownSoldier, "Soldier_2", face="4", headgear="nasal helm", livery="crimson"),
        ]
        soldier = self.soldiers[0].character
        self.warden.character.set_general_speed(soldier.general_speed * soldier.stature / self.warden.character.stature)
        self.mara = self.create_mara()

    def create_mara(self):
        places = {name: self.level.marker(name) for name in ("Mara", "MaraPost", "MaraExit")}
        roof = [self.level.marker(f"RoofFire_{number}").getPos(self.level.root) for number in range(1, 4)]
        return FireSetter(MaraVenn(self.loader, self.level.root), self.level, self.lighting, self.battle, places, roof, self.ignite)

    def ignite(self, place):
        self.fire.ignite(place, self.battle)

    def add_road_rebel(self, number):
        self.battle.add_rebel(UnboundRebel(self.loader, self.level.root), self.level.marker(f"RoadRebel_{number}"))
        rebel = self.battle.rebels[-1]
        rebel.visible_distance = 75.0
        rebel.attackers_at_once = 3
        rebel.full_health = rebel.health = 90.0
        return rebel

    def add_ally(self, person, marker, **clothes):
        ally = Ally(person(self.loader, self.level.root), self.level.marker(marker), self.level)
        ally.visible_distance = 75.0
        ally.answers_to_hero = False
        self.battle.add_ally(ally)
        ally.character.wardrobe.wear(**clothes)
        return ally

    def monk(self, marker, height, **clothes):
        churchman = Churchman(self.loader, self.level.root)
        churchman.set_height(height)
        churchman.wardrobe.wear(**clothes)
        return Bystander(churchman, self.level.marker(marker), self.level, self.lighting)

    def create_plot(self):
        remark = self.create_remark()
        self.worship = Worship(self, [
            self.monk("Monk_1", "short", face="2", hat="tonsure", rank="priest"),
            self.monk("Monk_2", "middle", face="3", hat="skullcap", rank="canon"),
        ], remark)
        gate = [self.mine.place + Vec3(*offset) for offset in ((0.6, 0, 0), (0, 1.1, 0), (0, -1.1, 0))]
        rally = [self.level.marker(f"Rally_{number}").getPos(self.level.root) for number in range(1, 4)]
        self.assault = Assault(self, self.warden, self.soldiers, self.mara, self.road_rebels, gate, rally)
        self.infirmary = self.create_infirmary()
        self.reunion = self.create_reunion()
        surprise = Line("Ser Aldren Vey", "Ser Aldren Vey: The crates from the docks. So the Mercy did go to the dying.", duration=6.0)
        return Storyline([self.assault, remark, self.worship, self.infirmary, Remark(self, surprise, self.infirmary.sees_mercy), self.reunion])

    def create_infirmary(self):
        chance = random.Random(17)
        patients = [
            self.patient("Bed_1", "laid_straight", face="1", stage="crusted", shift="linen"),
            self.patient("Bed_2", "laid_folded", face="2", stage="patches", shift="ash grey"),
            self.patient("Bed_3", "laid_straight", face="3", stage="half stone", shift="brown"),
            self.patient("Bed_4", "laid_folded", face="4", stage="crusted", shift="linen"),
            self.patient("Bed_5", "laid_straight", face="2", stage="half stone", shift="linen"),
        ]
        carer = self.resident(Townswoman, "Carer_1", ("talk", "give_directions"), chance, face="3", headgear="kerchief", layer="apron", colour="undyed")
        residents = [
            carer,
            self.resident(Townsman, "Carer_2", ("talk", "cough"), chance, face="4", headgear="coif", layer="apron", colour="slate"),
            self.resident(GreyingSick, "Sick_1", ("look_at_hands", "cough"), chance, face="4", stage="crusted", shift="brown"),
            self.resident(GreyingSick, "Sick_2", ("cough", "beg", "look_at_hands"), chance, face="1", stage="patches", shift="ash grey"),
        ]
        return Infirmary(self, patients, residents, carer, self.level.marker("Mercy").getPos(self.level.root))

    def patient(self, marker, pose, **clothes):
        person = GreyingSick(self.loader, self.level.root)
        person.wardrobe.wear(**clothes)
        return Patient(person, pose, self.level.marker(marker), self.level, self.lighting)

    def resident(self, kind, marker, habits, chance, **clothes):
        person = kind(self.loader, self.level.root)
        person.wardrobe.wear(**clothes)
        return Resident(person, self.level.marker(marker), self.level, self.lighting, habits, chance)

    def create_reunion(self):
        caelan = Follower(CaelanVey(self.loader, self.level.root), self.level.marker("Caelan"), self.level, self.lighting)
        return Reunion(self, caelan, Door(self.level, self.level.marker("SickroomDoor")), self.infirmary)

    def send_mara(self):
        self.mara.set_fire()

    def break_out_fire(self):
        self.fire.break_out(self.battle)

    def advance_place(self, dt):
        self.mine.advance(dt, self.hero, self.battle.allies)
        self.mara.update(dt)
        self.fire.advance(dt, self.player.eyes)
        if not self.plot.holds_player:
            self.fire.burn(dt, (self.hero, *self.battle.targets))

    @property
    def tally(self):
        return self.reunion.countdown or super().tally

    def create_remark(self):
        words = "\n".join((
            "Ser Aldren Vey: Dead bodies!",
            "People killed by the Greying!",
            "Normally they would stink, but the plague partially changed them to stone.",
        ))
        return Remark(self, Line("Ser Aldren Vey", words, mp3="acts/act1/ravenmoor_abbey/resources/catacombs.mp3", duration=7.30), self.sees_the_dead)

    def sees_the_dead(self):
        eyes = self.player.eyes
        if not self.player.grounded or eyes.z > 0:
            return False
        above = Vec3(0, 0, 0.3)
        return any((body.middle - eyes).length() < self.noticing_distance and self.battle.sight.clear(eyes, body.middle + above) for body in self.victims)

    def create_usables(self):
        altar = self.level.marker("Altar").getPos(self.level.root)
        pockets = Pockets(self.warden, 20, self), Pockets(self.soldiers[0], 1, self)
        return [Usable("E     search the altar", altar, self.search_altar), *pockets, *self.worship.usables, *self.infirmary.usables, *self.reunion.usables]

    def search_altar(self):
        self.tell("The candles are still burning. Someone prayed here a moment ago.")

    def stop(self):
        self.mine.remove()
        self.fire.remove()
        self.mara.remove()
        for body in self.victims:
            body.remove()
        super().stop()
