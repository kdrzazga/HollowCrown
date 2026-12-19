import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from common.runtime.viewer import WardrobeVillagerViewer
from SynodMember.synod import SynodMember

if __name__ == "__main__":
    WardrobeVillagerViewer(SynodMember, {"d": "decree", "k": "speak_rune", "b": "bless", "p": "whisper", "f": "cower"}).run()
