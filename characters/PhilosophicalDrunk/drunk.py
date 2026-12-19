import math

from Townsman.townsman import Townsman


class PhilosophicalDrunk(Townsman):
    def __init__(self, loader, parent):
        super().__init__(loader, parent)
        self.title = "Philosophical drunk"
        self.wardrobe.wear(face="3", headgear="cap", layer="tunic", colour="ochre")
        self.set_general_speed(0.65)
        self.sway_angle = 2.4
        self.sway_time = 0.0

    def advance(self, dt):
        super().advance(dt)
        self.sway_time += dt
        self.actor.setR(self.sway_angle * math.sin(self.sway_time * 1.3))
        self.actor.setP(0.6 * self.sway_angle * math.sin(self.sway_time * 0.9 + 1.0))
