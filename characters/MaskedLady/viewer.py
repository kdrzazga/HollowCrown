import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from common.runtime.viewer import WardrobeVillagerViewer
from MaskedLady.masked_lady import MaskedLady

if __name__ == "__main__":
    WardrobeVillagerViewer(MaskedLady, {"b": "curtsey", "t": "talk", "p": "whisper", "l": "titter", "d": "dance", "f": "cower"}).run()
