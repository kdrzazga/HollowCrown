import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from common.runtime.viewer import WardrobeVillagerViewer
from Townswoman.townswoman import Townswoman

if __name__ == "__main__":
    WardrobeVillagerViewer(Townswoman, {"t": "talk", "g": "give_directions", "c": "cough", "b": "beg", "f": "cower"}).run()
