import importlib.util
import shutil
import subprocess
import sys
from pathlib import Path


class ExeBuilder:
    def __init__(self, name="HollowCrown", entry="main.py", output="."):
        self.root = Path(__file__).resolve().parent
        self.name = name
        self.entry = self.root / entry
        self.output = (self.root / output).resolve()
        self.work = self.output / "build"
        self.frozen = self.work / "frozen"
        self.app = self.output / "dist" / name
        self.inside = self.app / "_internal"
        self.resource_folders = "acts", "game", "menu_actions"
        self.resource_types = {".glb", ".png", ".wav", ".mp3", ".ogg", ".ttf", ".otf"}
        self.embedded_folders = ("acts/intro/resources",)
        self.left_out = {"MagicSchoolTwo.ttf"}
        self.engine_libraries = "libpandagl.dll", "libp3windisplay.dll", "libp3openal_audio.dll", "libp3ffmpeg.dll", "cgGL.dll"
        self.largest_exe = 50_000_000

    def build(self):
        self.check_tools()
        self.embed_files()
        self.freeze()
        self.clear_old_app()
        shutil.copytree(self.frozen / self.name, self.app, dirs_exist_ok=True)
        self.copy_resources()
        self.copy_characters()
        self.check_result()
        self.report()

    def check_tools(self):
        missing = [module for module in ("PyInstaller", "panda3d", "gltf", "simplepbr") if not importlib.util.find_spec(module)]
        if missing:
            raise SystemExit(f"Missing in {sys.executable}: {', '.join(missing)}\nInstall with: \"{sys.executable}\" -m pip install pyinstaller panda3d panda3d-gltf panda3d-simplepbr")

    def embed_files(self):
        self.work.mkdir(parents=True, exist_ok=True)
        files = {folder: {found.name: found.read_bytes() for found in sorted((self.root / folder).iterdir()) if self.is_resource(found)} for folder in self.embedded_folders}
        (self.work / "embedded_files.py").write_text(f"FILES = {files!r}\n", encoding="utf-8")

    def is_resource(self, path):
        return path.suffix.lower() in self.resource_types and path.name not in self.left_out

    def is_embedded(self, path):
        return path.parent.relative_to(self.root).as_posix() in self.embedded_folders

    def freeze(self):
        command = [
            sys.executable, "-m", "PyInstaller", str(self.entry),
            "--name", self.name,
            "--onedir", "--windowed", "--noconfirm", "--clean",
            "--log-level", "WARN",
            "--distpath", str(self.frozen),
            "--workpath", str(self.work),
            "--specpath", str(self.work),
            "--paths", str(self.root),
            "--paths", str(self.root / "characters"),
            "--paths", str(self.work),
            "--hidden-import", "embedded_files",
            "--runtime-hook", str(self.root / "exe" / "mount_embedded.py"),
            "--copy-metadata", "panda3d-gltf",
            "--hidden-import", "gltf._loader",
            "--exclude-module", "tkinter",
            *self.engine_options(),
        ]
        print("Packing the program...", flush=True)
        subprocess.run(command, check=True, cwd=self.root)

    def clear_old_app(self):
        self.app.mkdir(parents=True, exist_ok=True)
        try:
            for old in self.app.iterdir():
                shutil.rmtree(old) if old.is_dir() else old.unlink()
        except PermissionError as problem:
            raise SystemExit(f"Cannot replace {problem.filename}; close the game and build again")

    def engine_options(self):
        engine = Path(importlib.util.find_spec("panda3d").origin).parent
        for library in self.engine_libraries:
            yield from ("--add-binary", f"{engine / library}:panda3d")
        for folder in ("etc", "models/audio"):
            yield from ("--add-data", f"{engine / folder}:panda3d/{folder}")

    def copy_resources(self):
        print("Copying levels, sounds and pictures...", flush=True)
        for folder in self.resource_folders:
            for source in (self.root / folder).rglob("*"):
                if self.is_resource(source) and not self.is_embedded(source):
                    self.copy(source, self.inside / source.relative_to(self.root))

    def copy_characters(self):
        print("Copying characters...", flush=True)
        for folder in self.character_folders():
            for source in folder.glob("*.motions.json"):
                self.copy(source, self.inside / folder.name / source.name)
            for model in folder.glob("*.glb"):
                if not model.name.endswith(".low.glb"):
                    self.copy(self.light_version(model), self.inside / folder.name / model.name)

    def character_folders(self):
        return sorted({found.parent for found in (self.root / "characters").glob("*/*.motions.json")})

    @staticmethod
    def light_version(model):
        light = model.with_name(f"{model.stem}.low.glb")
        if light.exists():
            return light
        if model.with_name(f"{model.stem}.motions.json").exists():
            raise SystemExit(f"{light} is missing; build the light model of {model.stem} first")
        return model

    @staticmethod
    def copy(source, target):
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, target)

    def check_result(self):
        missing = [library for library in self.engine_libraries if not next(self.inside.rglob(library), None)]
        if missing:
            raise SystemExit(f"The build has no {', '.join(missing)}")
        if next(self.app.rglob("*.blend"), None):
            raise SystemExit("A Blender file got into the build")
        if self.executable.stat().st_size > self.largest_exe:
            raise SystemExit(f"{self.executable.name} is over {self.largest_exe / 1e6:.0f} MB")

    @property
    def executable(self):
        return self.app / f"{self.name}.exe"

    def report(self):
        files = [found for found in self.app.rglob("*") if found.is_file()]
        characters = sum(self.size(self.inside / folder.name) for folder in self.character_folders())
        print(f"\n{self.executable}")
        print(f"  exe          {self.executable.stat().st_size / 1e6:7.1f} MB")
        print(f"  characters   {characters / 1e6:7.1f} MB")
        print(f"  whole folder {self.size(self.app) / 1e6:7.1f} MB in {len(files)} files")

    @staticmethod
    def size(folder):
        return sum(found.stat().st_size for found in folder.rglob("*") if found.is_file())


if __name__ == "__main__":
    ExeBuilder().build()
