from pathlib import Path

from acts.act2.lower_esk.opening import Opening
from game.blaze import Blaze
from game.bystander import Bystander
from game.cast import BrotherIlsen, GreyingSick, GunnarHollis, MaraVenn, MasterOduvar, TessalyRuhn, Townsman, Townswoman
from game.contact import Contact, ContactLines
from game.conversation import Line
from game.laid_body import LaidBody
from game.remark import Remark
from game.field_mission import FieldMission
from game.plot import Storyline


class LowerEsk(FieldMission):
    def __init__(self, app):
        self.message = "The Order hunts you. Lower Esk hides thieves, smugglers and the sick, and maybe the origin of the Greying."
        self.objectives = ["Find out where the Greying comes from.", "Stay out of the Order's reach."]
        super().__init__(app, Path(__file__).resolve().parent / "LowerEsk.glb", self.message, self.objectives)
        self.letter.hide()
        self.letter.open = False
        self.opening.arrival.after.append(self.show_objectives)

    def prepare_place(self):
        self.hero.receive_crossbow()
        self.ruin_fire = Blaze(self.level, self.places("RuinFlame"), [])
        self.ruin_light_color = (4.2, 4.2, 4.3, 1)
        for lantern in self.lighting.lanterns:
            if lantern.getName().startswith("Light_Ruin"):
                lantern.node().setColor(self.ruin_light_color)
        self.fresh_dead = self.lay_fresh_dead()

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

    def places(self, kind):
        return [marker.getPos(self.level.root) for marker in self.level.markers(kind)]

    def create_plot(self):
        self.townsfolk = [
            self.local(Townsman, "Folk_1", face="2", headgear="felt hat", colour="moss"),
            self.local(Townswoman, "Folk_2", face="3", headgear="kerchief", layer="apron", colour="undyed"),
            self.local(GreyingSick, "Folk_3", face="1", stage="patches", shift="ash grey"),
            self.local(Townsman, "Folk_4", face="4", headgear="coif", layer="apron", colour="slate"),
            self.local(GreyingSick, "Folk_5", face="3", stage="crusted", shift="brown"),
            self.local(Townswoman, "Folk_6", face="1", headgear="kerchief", colour="rust"),
            self.local(Townsman, "Folk_7", face="3", headgear="cap", colour="ochre"),
        ]
        gunnar = Bystander(GunnarHollis(self.loader, self.level.root), self.level.marker("Gunnar"), self.level, self.lighting)
        mara = Bystander(MaraVenn(self.loader, self.level.root), self.level.marker("Mara"), self.level, self.lighting)
        self.opening = Opening(self, gunnar, mara)
        lines = ContactLines()
        self.contacts = [
            self.contact(BrotherIlsen, "Ilsen", lines.ilsen()),
            self.contact(TessalyRuhn, "Tessaly", lines.tessaly()),
            self.contact(MasterOduvar, "Oduvar", lines.oduvar()),
        ]
        words = "Ser Aldren Vey: These are fresh. Days, not years. Only patches of stone on them. The Greying never kills this fast on its own."
        catacombs = Remark(self, Line("Ser Aldren Vey", words, duration=8.0), self.in_catacombs)
        return Storyline([self.opening.hunters, self.opening.arrival, *self.contacts, catacombs])

    def contact(self, kind, marker, lines):
        person = Bystander(kind(self.loader, self.level.root), self.level.marker(marker), self.level, self.lighting)
        return Contact(self, person, *lines)

    def create_usables(self):
        return [contact.usable for contact in self.contacts]

    def local(self, kind, marker, **clothes):
        person = kind(self.loader, self.level.root)
        person.wardrobe.wear(**clothes)
        local = Bystander(person, self.level.marker(marker), self.level, self.lighting)
        local.appear()
        return local

    def show_objectives(self):
        self.close("OBJECTIVES:", self.message, self.objectives, "Click or press E to begin", self.begin)

    def advance_place(self, dt):
        self.ruin_fire.advance(dt, self.app.camera.getPos(self.level.root))
        for local in self.townsfolk:
            local.advance(dt)

    def stop(self):
        self.ruin_fire.remove()
        for body in self.fresh_dead:
            body.remove()
        for local in self.townsfolk:
            local.remove()
        super().stop()
