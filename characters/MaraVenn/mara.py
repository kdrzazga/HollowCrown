from pathlib import Path

from common.runtime.character import CrossbowHunter


class MaraVenn(CrossbowHunter):
    def __init__(self, loader, parent):
        super().__init__(loader, parent, Path(__file__).resolve().parent, "MaraVenn")
        self.title = "Ser Mara Venn"
        self.set_stature(1.04)
        self.set_general_speed(0.95)
