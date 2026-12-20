import array
import math
import random
import wave
from pathlib import Path


class ExplosionSound:
    def __init__(self):
        self.rate = 22050
        self.seconds = 3.2
        self.random = random.Random(3)

    def samples(self):
        rumble, crackle = 0.0, 0.0
        for index in range(int(self.rate * self.seconds)):
            time = index / self.rate
            noise = self.random.uniform(-1, 1)
            openness = 0.02 + 0.45 * math.exp(-time * 9)
            rumble += (noise - rumble) * openness
            crackle += (noise - crackle) * 0.35
            boom = math.sin(2 * math.pi * (34 * time + 5.0 * (1 - math.exp(-time * 9)))) * math.exp(-time * 3.2)
            yield math.tanh(2.6 * (rumble * 2.2 * math.exp(-time * 1.5) + boom + crackle * 0.9 * math.exp(-time * 16)))

    def save(self, path):
        values = list(self.samples())
        fade = int(self.rate * 0.5)
        for step in range(fade):
            values[-1 - step] *= step / fade
        largest = max(map(abs, values))
        with wave.open(str(path), "wb") as sound:
            sound.setnchannels(1)
            sound.setsampwidth(2)
            sound.setframerate(self.rate)
            sound.writeframes(array.array("h", (int(value / largest * 31000) for value in values)).tobytes())


if __name__ == "__main__":
    ExplosionSound().save(Path(__file__).resolve().parent / "resources" / "explosion.wav")
