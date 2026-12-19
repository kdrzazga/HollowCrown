import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from Churchman.churchman import Churchman
from common.runtime.viewer import WardrobeVillagerViewer


class ChurchmanViewer(WardrobeVillagerViewer):
    def help_lines(self):
        return f"{super().help_lines()}\nJ next height (short, middle, tall)"

    def bind_controls(self):
        super().bind_controls()
        self.accept("j", self.character.next_height)

    def status_line(self):
        return f"height: {self.character.height}     {super().status_line()}"


if __name__ == "__main__":
    ChurchmanViewer(Churchman, {"b": "bless", "p": "preach", "k": "pray", "g": "give_mercy", "f": "cower"}).run()
