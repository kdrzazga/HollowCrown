import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from common.runtime.viewer import SwordsmanViewer
from DukeOfCorvain.duke import DukeOfCorvain


class DukeViewer(SwordsmanViewer):
    def help_lines(self):
        return f"{super().help_lines()}\nS salute     H mask on / off"

    def bind_controls(self):
        super().bind_controls()
        self.accept("s", self.character.perform, ["salute"])
        self.accept("h", self.character.toggle_mask)


if __name__ == "__main__":
    DukeViewer(DukeOfCorvain).run()
