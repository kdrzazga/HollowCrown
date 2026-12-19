import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from common.runtime.viewer import VillagerViewer
from TessalyRuhn.tessaly import TessalyRuhn

if __name__ == "__main__":
    VillagerViewer(TessalyRuhn, {"c": "count_favours", "p": "show_pass", "e": "show_seals", "u": "shrug", "k": "check_street"}).run()
