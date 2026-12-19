import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from common.runtime.viewer import WardrobeVillagerViewer
from GreyingSick.greying_sick import GreyingSick

if __name__ == "__main__":
    WardrobeVillagerViewer(GreyingSick, {"t": "talk", "c": "cough", "b": "beg", "l": "look_at_hands", "p": "petrify", "f": "cower"}).run()
