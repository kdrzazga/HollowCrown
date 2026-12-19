import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from common.runtime.viewer import VillagerViewer
from Fisherwoman.fisherwoman import Fisherwoman

if __name__ == "__main__":
    VillagerViewer(Fisherwoman, {"q": "ask", "k": "leave_knife", "o": "offer_wrists", "t": "thank"}).run()
