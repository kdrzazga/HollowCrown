from pathlib import Path

from common.runtime.character import Villager


class Fisherwoman(Villager):
    def __init__(self, loader, parent):
        super().__init__(loader, parent, Path(__file__).resolve().parent, "Fisherwoman")
        self.title = "The Fisherwoman"
        self.set_stature(0.93)
        self.set_general_speed(0.7)
