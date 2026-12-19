from pathlib import Path

from common.runtime.character import Swordsman
from common.runtime.wardrobe import Wardrobe


class LanternWarden(Swordsman):
    def __init__(self, loader, parent):
        super().__init__(loader, parent, Path(__file__).resolve().parent, "LanternWarden")
        self.title = "Lantern Warden"
        self.set_stature(1.04)
        self.set_general_speed(0.90)
        self.grafts = {"ironhand": "Graft.Ironhand", "wardweave": "Graft.Wardweave", "stormstride": "Graft.Stormstride"}
        choices = {
            "face": {"1": ["Head.1"], "2": ["Head.2"], "3": ["Head.3"], "4": ["Head.4"], "5": ["Head.5"]},
            "headgear": {"lantern helm": ["Helm", "Coif"], "coif": ["Coif"], "bare head": ["Hair.{face}"]},
            "graft": {graft: [part] for graft, part in self.grafts.items()},
        }
        self.wardrobe = Wardrobe(self, choices, {})
        self.ward_light = self.mesh("WardLight")
        self.ward_light.hide()

    @property
    def graft(self):
        return self.wardrobe.worn["graft"]

    def check_move(self, move):
        super().check_move(move)
        if move in self.grafts and move != self.graft:
            raise ValueError(f"This Warden carries the {self.graft} graft, not {move}")

    def use_graft(self):
        self.perform(self.graft)

    def advance(self, dt):
        super().advance(dt)
        if "ward" in self.open_windows:
            self.ward_light.show()
        else:
            self.ward_light.hide()
