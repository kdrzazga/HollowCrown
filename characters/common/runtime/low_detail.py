from pathlib import Path

from panda3d.core import Filename


class LowDetailLoader:
    def __init__(self, loader):
        self.loader = loader

    def loadModel(self, filename):
        full = Path(Filename(filename).toOsSpecific())
        light = full.with_name(f"{full.stem}.low.glb")
        return self.loader.loadModel(Filename.fromOsSpecific(str(light if light.exists() else full)))
