import array
import math
import random
import wave
from pathlib import Path


class FlameSound:
    def __init__(self):
        self.rate = 22050
        self.seconds = 5.5
        self.burning = 5.0
        self.random = random.Random(29)
        self.roar_share, self.hiss_share = 0.07, 0.45

    def samples(self):
        roar, hiss = 0.0, 0.0
        for index in range(int(self.rate * self.seconds)):
            time = index / self.rate
            noise = self.random.uniform(-1, 1)
            roar += (noise - roar) * self.roar_share
            hiss += (noise - hiss) * self.hiss_share
            flutter = 0.8 + 0.2 * math.sin(2 * math.pi * 11 * time + 3 * math.sin(2 * math.pi * 1.7 * time))
            fading = max(0.0, 1 - max(0.0, time - self.burning) / (self.seconds - self.burning))
            ignition = 1 + 1.2 * math.exp(-time * 6)
            yield math.tanh(min(1.0, time / 0.05) * fading * ignition * flutter * (4.0 * roar + 0.30 * (hiss - roar)))

    def save(self, path):
        values = list(self.samples())
        largest = max(map(abs, values))
        with wave.open(str(path), "wb") as sound:
            sound.setnchannels(1)
            sound.setsampwidth(2)
            sound.setframerate(self.rate)
            sound.writeframes(array.array("h", (int(value / largest * 26000) for value in values)).tobytes())


if __name__ == "__main__":
    FlameSound().save(Path(__file__).resolve().parent / "resources" / "flame.wav")
