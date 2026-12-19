import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from RebelInformant.informant import RebelInformant
from common.runtime.viewer import VillagerViewer

if __name__ == "__main__":
    VillagerViewer(RebelInformant, {"t": "talk", "g": "give_directions", "c": "cough", "b": "beg", "f": "cower"}).run()
