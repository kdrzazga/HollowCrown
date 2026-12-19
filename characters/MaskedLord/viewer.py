import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from common.runtime.viewer import WardrobeVillagerViewer
from MaskedLord.masked_lord import MaskedLord

if __name__ == "__main__":
    WardrobeVillagerViewer(MaskedLord, {"b": "bow", "t": "talk", "p": "whisper", "l": "titter", "d": "dance", "f": "cower"}).run()
