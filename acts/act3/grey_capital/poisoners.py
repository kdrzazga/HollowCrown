from game.plot import Plot
from game.usable import Usable


class Poisoners(Plot):
    def __init__(self, mission, wardens, inquisitor, mercy):
        self.mission, self.wardens, self.inquisitor, self.mercy = mission, wardens, inquisitor, mercy
        self.doses_in_case = 6
        level, root = mission.level, mission.level.root
        self.has_order, self.well_covered = False, False
        self.order_points, self.mercy_points, self.well_points = 25, 10, 30
        self.order = Usable("E     read the sealed order", level.marker("SealedOrder").getPos(root), self.read_order)
        self.case = Usable("E     take the case of Mercy", level.marker("MercyCase").getPos(root), self.take_mercy)
        self.well = Usable("E     cover the clean well", level.marker("SecondWell").getPos(root), self.cover_well)
        self.order.reach, self.case.reach, self.well.reach = 1.9, 1.9, 2.3
        level.part("Decor_WellCover").hide()
        inquisitor.appear()

    @property
    def usables(self):
        return [self.order, self.case, self.well]

    @property
    def guarded(self):
        return any(warden.alive and warden.alarmed for warden in self.wardens)

    def advance(self, dt, intent):
        self.inquisitor.advance(dt)
        character = self.inquisitor.character
        if self.guarded and character.gesture != "cower":
            character.perform("cower")
        elif not self.guarded and not character.gesture and all(warden.alive for warden in self.wardens):
            character.perform("bless")

    def read_order(self):
        self.has_order = True
        self.mission.level.part("Decor_SealedOrder").hide()
        self.mission.experience.earn("The Synod's order found", self.order_points)
        pages = [
            "To the garrison of the Mine Gate, by the seal of the Synod of the Veil.",
            "Nine wells are to be blessed before dawn. Nobody leaves the capital until the coughing stops.",
            "The garrison will be told that its own barrels are safe. The ninth well fills them.",
            "When the city is quiet, the gate may be opened for the carts.",
        ]
        self.mission.close("BY ORDER OF THE SYNOD", "The wax is still soft.", pages, "Click or press E to close the order", self.close_order)

    def close_order(self):
        self.mission.hud.show()
        self.mission.tell("Aldren: The guards at the gate are drinking it too. Somebody should tell them.", 7.0)

    def take_mercy(self):
        self.mercy.add(self.doses_in_case)
        self.mission.level.part("Decor_MercyCase").hide()
        self.mission.experience.earn("Mercy taken from the poisoners", self.mercy_points)
        self.mission.tell("Six doses of Mercy, now on the belt. One of them cures the well sickness. The people in the shelter on the west street need them too.", 8.0)

    def cover_well(self):
        self.well_covered = True
        self.mission.level.part("Decor_WellCoverRest").hide()
        self.mission.level.part("Decor_WellCover").show()
        self.mission.experience.earn("A clean well saved", self.well_points)
        self.mission.tell("One well they never got to. Somebody will live because of it.", 5.0)

    def remove(self):
        self.inquisitor.remove()
