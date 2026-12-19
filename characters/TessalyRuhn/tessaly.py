from pathlib import Path

from common.runtime.character import Villager


class TessalyRuhn(Villager):
    def __init__(self, loader, parent):
        super().__init__(loader, parent, Path(__file__).resolve().parent, "TessalyRuhn")
        self.title = "Tessaly Ruhn"
        self.set_stature(0.91)
        self.set_general_speed(1.05)
