import array
import math
import random
import wave
from pathlib import Path


class Resonance:
    def __init__(self, rate, frequency, width):
        radius = math.exp(-math.pi * width / rate)
        self.first, self.second = 2 * radius * math.cos(2 * math.pi * frequency / rate), -radius * radius
        self.gain = 1 - radius
        self.last, self.before = 0.0, 0.0

    def filter(self, value):
        result = self.gain * value + self.first * self.last + self.second * self.before
        self.last, self.before = result, self.last
        return result


class CoughSound:
    def __init__(self):
        self.rate = 22050
        self.seconds = 0.95
        self.random = random.Random(9)
        self.coughs = (0.02, 1.0, 175.0), (0.40, 0.75, 155.0)
        self.throat = [(Resonance(self.rate, frequency, width), share) for frequency, width, share in ((620, 160, 1.0), (1180, 220, 0.8), (2650, 380, 0.5))]

    def breath(self, time):
        total, phase = 0.0, 0.0
        for start, strength, pitch in self.coughs:
            since = time - start
            if since < 0:
                continue
            attack = min(1.0, since / 0.006)
            phase = (pitch * (1 - math.exp(-2.2 * since)) / 2.2) % 1.0
            noise = self.random.uniform(-1, 1) * (math.exp(-since * 15) + 0.8 * math.exp(-since * 70))
            voice = (2 * phase - 1) * 0.55 * math.exp(-since * 11)
            total += strength * attack * (noise + voice)
        return total

    def samples(self):
        for index in range(int(self.rate * self.seconds)):
            breath = self.breath(index / self.rate)
            yield math.tanh(4.0 * sum(share * resonance.filter(breath) for resonance, share in self.throat))

    def save(self, path):
        values = list(self.samples())
        fade = int(self.rate * 0.1)
        for step in range(fade):
            values[-1 - step] *= step / fade
        largest = max(map(abs, values))
        with wave.open(str(path), "wb") as sound:
            sound.setnchannels(1)
            sound.setsampwidth(2)
            sound.setframerate(self.rate)
            sound.writeframes(array.array("h", (int(value / largest * 26000) for value in values)).tobytes())


if __name__ == "__main__":
    CoughSound().save(Path(__file__).resolve().parent / "resources" / "cough.wav")
