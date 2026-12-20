from pathlib import Path

from panda3d.core import AudioSound, Filename


class Voice:
    def __init__(self, loader):
        self.loader = loader
        self.root = Path(__file__).resolve().parents[1]
        self.sound = None
        self.paused_at = None

    def delivered(self, mp3):
        return bool(mp3) and (self.root / mp3).is_file()

    def load(self, mp3):
        return self.loader.loadSfx(Filename.fromOsSpecific(str(self.root / mp3)))

    @property
    def speaking(self):
        return self.sound is not None and self.sound.status() == AudioSound.PLAYING

    @property
    def finished(self):
        return self.sound is not None and self.paused_at is None and self.sound.length() > 0 and not self.speaking

    def speak(self, line):
        self.stop()
        if line and self.delivered(line.mp3):
            self.sound = self.load(line.mp3)
            self.sound.play()

    def pause(self):
        if self.speaking:
            self.paused_at = self.sound.getTime()
            self.sound.stop()

    def resume(self):
        if self.paused_at is not None:
            self.sound.setTime(self.paused_at)
            self.sound.play()
            self.paused_at = None

    def stop(self):
        if self.sound:
            self.sound.stop()
        self.sound = None
        self.paused_at = None
