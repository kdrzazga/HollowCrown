import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import simplepbr

from common.runtime.viewer import CharacterViewer
from TheChoir.choir import Choir


class ChoirViewer(CharacterViewer):
    def __init__(self):
        super().__init__(Choir)
        self.presets = {"1": (0.0, 6.0, 7.2, 1.00), "2": (0.0, 3.0, 2.6, 1.45), "3": (0.0, 1.0, 0.85, 1.72), "4": (180.0, 8.0, 7.2, 1.00), "5": (65.0, 8.0, 7.2, 1.00)}
        self.apply_preset("1")

    def start_renderer(self):
        simplepbr.init(msaa_samples=2, max_lights=4, use_normal_maps=False, use_emission_maps=True, exposure=0.0, enable_shadows=False, use_hardware_skinning=True)

    def help_lines(self):
        return (
            "THE CHOIR\n"
            "S speak / fall silent     T talk with one gesture     B reach out     F cower\n"
            "1 everyone   2 middle   3 face   4 back   5 side\n"
            "Left drag rotate     Right drag raise / lower     Wheel zoom\n"
            "Space turntable     M wireframe     Esc quit"
        )

    def bind_gaits(self):
        self.accept("s", self.character.toggle_speech)
        for key, gesture in (("t", "talk"), ("b", "beg"), ("f", "cower")):
            self.accept(key, self.character.perform, [gesture])

    def status_line(self):
        return f"{len(self.character.voices)} voices     {self.character.gesture or ('speaking' if self.character.speaking else 'silent')}"


if __name__ == "__main__":
    ChoirViewer().run()
