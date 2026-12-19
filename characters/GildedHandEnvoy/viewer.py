import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from common.runtime.viewer import VillagerViewer
from GildedHandEnvoy.envoy import GildedHandEnvoy

if __name__ == "__main__":
    VillagerViewer(GildedHandEnvoy, {"t": "talk", "b": "bow", "o": "offer_bargain", "p": "weigh_price", "n": "refuse"}).run()
