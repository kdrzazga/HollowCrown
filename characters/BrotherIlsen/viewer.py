import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from BrotherIlsen.ilsen import BrotherIlsen
from common.runtime.viewer import VillagerViewer

if __name__ == "__main__":
    VillagerViewer(BrotherIlsen, {"e": "read_runes", "t": "touch_graft", "l": "listen", "o": "offer_map", "n": "warn"}).run()
