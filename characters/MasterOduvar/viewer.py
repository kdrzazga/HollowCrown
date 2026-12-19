import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from common.runtime.viewer import VillagerViewer
from MasterOduvar.oduvar import MasterOduvar

if __name__ == "__main__":
    VillagerViewer(MasterOduvar, {"l": "inspect", "t": "test_tools", "o": "operate", "p": "name_price", "h": "laugh"}).run()
