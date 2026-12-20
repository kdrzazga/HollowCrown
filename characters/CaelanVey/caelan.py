from pathlib import Path

from common.runtime.character import KnifeFighter


class CaelanVey(KnifeFighter):
    def __init__(self, loader, parent):
        super().__init__(loader, parent, Path(__file__).resolve().parent, "CaelanVey")
        self.title = "Caelan Vey"
        self.set_general_speed(1.15)

    def stand_up(self):
        self.set_gait("idle")
        self.start_action("stand_up")

    def drop_to_knees(self):
        self.start_fall("rune_forward")
        self.set_gait("rune_kneel")

    def fall_to_rune(self):
        self.dead = True
        self.start_fall("rune_death_forward")
