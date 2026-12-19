from pathlib import Path

from common.runtime.character import Villager
from common.runtime.wardrobe import Wardrobe


class SynodMember(Villager):
    def __init__(self, loader, parent):
        super().__init__(loader, parent, Path(__file__).resolve().parent, "SynodMember")
        self.title = "Synod of the Veil"
        self.set_stature(1.02)
        self.set_general_speed(0.75)
        offices = {"crown": (0.46, 0.05, 0.07), "church": (0.78, 0.60, 0.28), "mines": (0.13, 0.19, 0.27)}
        self.wardrobe = Wardrobe(self, {}, {"office": {office: {"OfficeStole": tone} for office, tone in offices.items()}})
