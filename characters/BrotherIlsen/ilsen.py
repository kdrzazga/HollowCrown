from pathlib import Path

from common.runtime.character import Villager


class BrotherIlsen(Villager):
    def __init__(self, loader, parent):
        super().__init__(loader, parent, Path(__file__).resolve().parent, "BrotherIlsen")
        self.title = "Brother Ilsen"
        self.set_stature(0.92)
        self.set_general_speed(0.7)
