import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from common.runtime.viewer import HeavyFighterViewer
from GunnarHollis.gunnar import GunnarHollis

if __name__ == "__main__":
    HeavyFighterViewer(GunnarHollis).run()
