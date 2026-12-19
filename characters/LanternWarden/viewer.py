import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from common.runtime.viewer import GraftFighterViewer
from LanternWarden.lantern_warden import LanternWarden

if __name__ == "__main__":
    GraftFighterViewer(LanternWarden).run()
