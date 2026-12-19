from pathlib import Path

from common.runtime.character import Villager


class GildedHandEnvoy(Villager):
    def __init__(self, loader, parent):
        super().__init__(loader, parent, Path(__file__).resolve().parent, "GildedHandEnvoy")
        self.title = "Envoy of the Gilded Hand"
        self.set_stature(0.95)
        self.set_general_speed(0.9)
