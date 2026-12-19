import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from common.runtime.viewer import CrossbowHunterViewer
from MaraVenn.mara import MaraVenn

if __name__ == "__main__":
    CrossbowHunterViewer(MaraVenn).run()
