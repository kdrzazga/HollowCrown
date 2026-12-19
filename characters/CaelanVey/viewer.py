import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from CaelanVey.caelan import CaelanVey
from common.runtime.viewer import KnifeFighterViewer

if __name__ == "__main__":
    KnifeFighterViewer(CaelanVey).run()
