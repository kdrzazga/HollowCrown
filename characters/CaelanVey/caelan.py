from pathlib import Path

from common.runtime.character import KnifeFighter


class CaelanVey(KnifeFighter):
    def __init__(self, loader, parent):
        super().__init__(loader, parent, Path(__file__).resolve().parent, "CaelanVey")
        self.title = "Caelan Vey"
        self.set_general_speed(1.15)
