import sys
from pathlib import Path

from embedded_files import FILES
from panda3d.core import Filename, VirtualFileMountRamdisk, VirtualFileSystem


def mount_embedded():
    system = VirtualFileSystem.getGlobalPtr()
    inside = Path(sys._MEIPASS).resolve()
    for folder, files in FILES.items():
        place = Filename.fromOsSpecific(str(inside / folder))
        system.mount(VirtualFileMountRamdisk(), place, 0)
        for name, content in files.items():
            if not system.writeFile(Filename(place, name), content, False):
                raise OSError(f"Cannot unpack {folder}/{name}")


mount_embedded()
