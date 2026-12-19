from pathlib import Path

from common.runtime.character import Swordsman


class AldrenVey(Swordsman):
    def __init__(self, loader, parent):
        super().__init__(loader, parent, Path(__file__).resolve().parent, "AldrenVey")
        self.title = "Ser Aldren Vey"
