import array
import math
import random
import wave
from pathlib import Path


class StoneSound:
    def __init__(self):
        self.rate = 22050
        self.seconds = 6.2
        self.random = random.Random(17)
        self.rumble_share, self.grit_share = 0.030, 0.35

    def samples(self):
        rumble, grit = 0.0, 0.0
        for index in range(int(self.rate * self.seconds)):
            time = index / self.rate
            noise = self.random.uniform(-1, 1)
            rumble += (noise - rumble) * self.rumble_share
            grit += (noise - grit) * self.grit_share
            judder = 0.65 + 0.35 * math.sin(2 * math.pi * 5.3 * time + 2.0 * math.sin(2 * math.pi * 0.7 * time))
            envelope = min(1.0, time / 0.25, (self.seconds - time) / 0.5)
            yield math.tanh(envelope * judder * (6.0 * rumble + 0.35 * (grit - rumble)))

    def save(self, path):
        values = list(self.samples())
        largest = max(map(abs, values))
        with wave.open(str(path), "wb") as sound:
            sound.setnchannels(1)
            sound.setsampwidth(2)
            sound.setframerate(self.rate)
            sound.writeframes(array.array("h", (int(value / largest * 24000) for value in values)).tobytes())


if __name__ == "__main__":
    StoneSound().save(Path(__file__).resolve().parent / "resources" / "stone.wav")
