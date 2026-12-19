from pathlib import Path

from common.runtime.character import Villager


class MasterOduvar(Villager):
    def __init__(self, loader, parent):
        super().__init__(loader, parent, Path(__file__).resolve().parent, "MasterOduvar")
        self.title = "Master Oduvar"
        self.set_stature(0.97)
        self.set_general_speed(0.75)
