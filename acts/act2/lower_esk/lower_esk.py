import random
from pathlib import Path

from acts.act2.lower_esk.cold_iron import ColdIron
from acts.act2.lower_esk.escape import Escape
from acts.act2.lower_esk.fire_trap import FireTrap
from acts.act2.lower_esk.fresh_dead import FreshDead
from acts.act2.lower_esk.hay_fire import HayFire
from acts.act2.lower_esk.manhunt import Manhunt
from acts.act2.lower_esk.opening import Opening
from acts.act2.lower_esk.paper_trail import PaperTrail
from acts.act2.lower_esk.workshop import Workshop
from game.blaze import Blaze
from game.bystander import Bystander
from game.cast import BrotherIlsen, CrownSoldier, DockGuard, GreyingSick, GuardDog, GunnarHollis, LanternWarden, MaraVenn, MasterOduvar, TessalyRuhn, Townsman, Townswoman
from game.contact import Contact, ContactLines
from game.conversation import Line
from game.crowd import Crowd, Host, Stroller
from game.laid_body import LaidBody
from game.remark import Remark
from game.field_mission import FieldMission
from game.plot import Storyline
from game.pockets import Pockets
from game.stairway import Stairway


class LowerEsk(FieldMission):
    def __init__(self, app):
        self.message = "The Order hunts you. Lower Esk hides thieves, smugglers and the sick, and maybe the origin of the Greying."
        self.objectives = ["Talk to Brother Ilsen.", "Find out where the Greying comes from.", "Stay out of the Order's reach."]
        super().__init__(app, Path(__file__).resolve().parent / "LowerEsk.glb", self.message, self.objectives)
        if self.opening:
            self.letter.hide()
            self.letter.open = False
            self.opening.arrival.after.append(self.show_objectives)

    def prepare_place(self):
        self.drowning_height = -8.0
        self.hero.receive_crossbow()
        self.ruin_fire = Blaze(self.level, self.places("RuinFlame"), [])
        self.ruin_light_color = (4.2, 4.2, 4.3, 1)
        for lantern in self.lighting.lanterns:
            if lantern.getName().startswith("Light_Ruin"):
                lantern.node().setColor(self.ruin_light_color)
        for number in (3, 6):
            food = self.level.model.findAllMatches(f"**/Decor_Food_*_{number}_*")
            self.lighting.light_room(f"HouseLight_{number}", [self.level.part(f"Solid_Room_{number}"), *food])
        self.fresh_dead = self.lay_fresh_dead()
        if self.app.story.get("tessaly"):
            self.player.place(self.level.marker("Refuge_1"))
            self.avatar.place()

    def lay_fresh_dead(self):
        return [
            self.lay("FreshDead_1", "laid_straight", face="2", stage="patches", shift="linen"),
            self.lay("FreshDead_2", "laid_folded", face="2", stage="crusted", shift="ash grey"),
            self.lay("FreshDead_3", "laid_straight", face="1", stage="patches", shift="brown"),
            self.lay("FreshDead_4", "laid_reaching", face="4", stage="crusted", shift="linen"),
            self.lay("FreshDead_5", "laid_reaching", face="3", stage="patches", shift="brown"),
            self.lay("FreshDead_6", "laid_folded", face="1", stage="crusted", shift="ash grey"),
            self.lay("FreshDead_7", "laid_straight", face="4", stage="patches", shift="linen"),
        ]

    def lay(self, marker, pose, **clothes):
        person = GreyingSick(self.loader, self.level.root)
        person.wardrobe.wear(**clothes)
        return LaidBody(person, pose, self.level.marker(marker), self.level, self.lighting)

    def in_catacombs(self):
        place = self.player.body.getPos()
        entry = self.level.marker("CatacombEntry").getPos(self.level.root)
        return self.player.grounded and place.z < entry.z + 0.5 and (place - entry).getXy().length() < 9.0

    @property
    def in_catacombs_depth(self):
        return self.player.body.getZ() < self.level.marker("CatacombEntry").getZ(self.level.root) + 1.0

    def places(self, kind):
        return [marker.getPos(self.level.root) for marker in self.level.markers(kind)]

    def create_enemies(self):
        root = self.level.root
        self.battle.stairway = Stairway(self.level.marker("MonkWalk_6").getPos(root), self.level.marker("MonkWalk_7").getPos(root))
        self.sentries = []
        for marker in ("Sentry_1", "Sentry_2"):
            sentry = self.battle.add_sentry(CrownSoldier(self.loader, self.level.root), self.level.marker(marker))
            sentry.character.wardrobe.wear(headgear="nasal helm", livery="crimson")
            self.sentries.append(sentry)
        self.courier = self.battle.add_fallen(LanternWarden(self.loader, self.level.root), self.level.marker("Courier"), True)
        self.courier.character.wardrobe.wear(headgear="coif")
        if not self.app.story.get("oduvar"):
            for marker in self.level.markers("MoorDog"):
                self.battle.add_dog(GuardDog(self.loader, self.level.root), marker)

    def create_plot(self):
        self.townsfolk = [
            self.local(Townsman, "Folk_1", face="2", headgear="felt hat", colour="moss"),
            self.local(Townswoman, "Folk_2", face="3", headgear="kerchief", layer="apron", colour="undyed"),
            self.local(GreyingSick, "Folk_3", face="1", stage="patches", shift="ash grey"),
            self.local(Townsman, "Folk_4", face="4", headgear="coif", layer="apron", colour="slate"),
            self.local(GreyingSick, "Folk_5", face="3", stage="crusted", shift="brown"),
            self.local(Townswoman, "Folk_6", face="1", headgear="kerchief", colour="rust"),
            self.local(Townsman, "Folk_7", face="3", headgear="cap", colour="ochre"),
            self.local(Townsman, "Clerk_1", face="4", headgear="coif", colour="slate"),
            self.local(Townsman, "Clerk_2", face="1", headgear="cap", colour="slate"),
        ]
        self.neighbours, clerks = self.townsfolk[:7], self.townsfolk[7:]
        self.hay_fire = HayFire(self, self.sentries, clerks)
        self.opening = None if self.app.story.get("esk_opening_seen") else self.create_opening()
        lines = ContactLines()
        self.contacts = [
            self.contact(BrotherIlsen, "Ilsen", lines.ilsen()),
            self.contact(TessalyRuhn, "Tessaly", lines.tessaly()),
            self.contact(MasterOduvar, "Oduvar", lines.oduvar()),
        ]
        words = "Ser Aldren Vey: These are fresh. Days, not years. Only patches of stone on them. The Greying never kills this fast on its own."
        catacombs = Remark(self, Line("Ser Aldren Vey", words, duration=8.0), self.in_catacombs)
        self.crowd = self.create_crowd()
        self.street_fights = lines.street_fights()
        self.fresh_dead_quest = self.create_fresh_dead_quest()
        self.paper_trail = PaperTrail(self, self.contacts[1], self.sentries)
        self.cold_iron = ColdIron(self, self.contacts[2], self.courier, self.battle.dogs)
        self.workshop = Workshop(self, self.contacts[2], self.cold_iron.lines.strengthen)
        self.manhunt = self.create_manhunt()
        self.escape = Escape(self, self.contacts[0])
        self.manhunt.on_arrival.append(self.escape.offer)
        self.fire_trap = FireTrap(self)
        sighting = Remark(self, self.manhunt.lines.sighting(), self.manhunt.recognised)
        scenes = [self.opening.hunters, self.opening.arrival] if self.opening else []
        return Storyline([*scenes, *self.contacts, catacombs, self.fresh_dead_quest, self.paper_trail, self.cold_iron, self.workshop, self.manhunt, sighting, self.escape])

    def discuss_street_fights(self):
        for contact, topic in zip(self.contacts, self.street_fights):
            contact.topics.update(topic)
        self.street_fights = []

    def create_manhunt(self):
        gunnar, mara = GunnarHollis(self.loader, self.level.root), MaraVenn(self.loader, self.level.root)
        for hunter in (gunnar, mara):
            hunter.actor.hide()
        return Manhunt(self, self.paper_trail, self.contacts, gunnar, mara, random.Random(31))

    def create_crowd(self):
        chance = random.Random(23)
        markers = chance.sample(list(self.level.markers("Stroll")), 25)
        strollers = [self.stroller(Townswoman if number < 2 else Townsman, marker, chance) for number, marker in enumerate(markers)]
        hosts = [Host(person, ("talk", "cough") if isinstance(person.character, GreyingSick) else ("talk", "give_directions")) for person in self.neighbours]
        for contact, gestures in zip(self.contacts, (("listen", "warn"), ("shrug", "count_favours"), ("laugh", "name_price"))):
            hosts.append(Host(contact.partner, gestures))
        return Crowd(self.level, self.battle.sight, self.player, strollers, hosts, chance)

    def stroller(self, kind, marker, chance):
        person = kind(self.loader, self.level.root)
        person.wardrobe.wear_random(chance)
        person.set_general_speed(person.general_speed * chance.uniform(0.85, 1.1))
        return Stroller(person, marker, self.level, self.lighting, chance.uniform(0.0, 6.0))

    def create_opening(self):
        gunnar = Bystander(GunnarHollis(self.loader, self.level.root), self.level.marker("Gunnar"), self.level, self.lighting)
        mara = Bystander(MaraVenn(self.loader, self.level.root), self.level.marker("Mara"), self.level, self.lighting)
        return Opening(self, gunnar, mara)

    def create_fresh_dead_quest(self):
        posts = [self.level.marker("Carrier_1"), self.level.marker("Carrier_2")]
        carriers = [] if self.app.story.get("ilsen") else [DockGuard(self.loader, self.level.root) for _ in posts]
        for carrier in carriers:
            carrier.actor.hide()
        return FreshDead(self, self.contacts[0], self.fresh_dead, carriers, posts)

    @property
    def tally(self):
        if self.escape.tracker:
            return self.escape.tracker
        quests = [self.paper_trail, self.fresh_dead_quest, self.cold_iron]
        place = self.player.body.getPos()
        nearby = self.fresh_dead_quest if place.z < -1.0 else self.cold_iron if place.x < 0 else self.paper_trail
        way_out = "Find a way out" if self.manhunt.aware else ""
        return next((quest.tracker for quest in (nearby, *quests) if quest.tracker), way_out)

    def contact(self, kind, marker, lines):
        person = Bystander(kind(self.loader, self.level.root), self.level.marker(marker), self.level, self.lighting)
        return Contact(self, person, *lines)

    def create_usables(self):
        return [self.hay_fire.usable, self.fire_trap.usable, self.manhunt.gossip, *(contact.usable for contact in self.contacts), *self.fresh_dead_quest.usables, *self.paper_trail.usables, *self.cold_iron.usables, *self.create_pockets()]

    def create_pockets(self):
        sentry_silver, townsman_silver = 10, 3
        return [*(Pockets(sentry, sentry_silver, self) for sentry in self.sentries), *(Pockets(person, townsman_silver, self) for person in self.crowd.people)]

    def local(self, kind, marker, **clothes):
        person = kind(self.loader, self.level.root)
        person.wardrobe.wear(**clothes)
        local = Bystander(person, self.level.marker(marker), self.level, self.lighting)
        local.appear()
        return local

    def show_objectives(self):
        self.app.story["esk_opening_seen"] = True
        self.close("OBJECTIVES:", self.message, self.objectives, "Click or press E to begin", self.begin)

    def advance_place(self, dt):
        eyes = self.app.camera.getPos(self.level.root)
        self.ruin_fire.advance(dt, eyes)
        self.hay_fire.advance(dt, eyes)
        self.fire_trap.advance(dt)
        for local in self.townsfolk:
            local.advance(dt, self.hay_fire.lead(local))
        self.crowd.advance(dt)
        if self.crowd.blood_spilled and self.street_fights:
            self.discuss_street_fights()

    def stop(self):
        self.ruin_fire.remove()
        self.hay_fire.remove()
        self.fire_trap.remove()
        for body in self.fresh_dead:
            body.remove()
        for local in self.townsfolk:
            local.remove()
        self.crowd.remove()
        super().stop()
