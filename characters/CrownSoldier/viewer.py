import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from common.runtime.viewer import ShieldFighterViewer
from CrownSoldier.crown_soldier import CrownSoldier

if __name__ == "__main__":
    ShieldFighterViewer(CrownSoldier).run()
