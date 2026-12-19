import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from common.runtime.viewer import WardrobeClubmanViewer
from UnboundRebel.unbound_rebel import UnboundRebel

if __name__ == "__main__":
    WardrobeClubmanViewer(UnboundRebel).run()
