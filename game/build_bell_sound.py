import array
import math
import wave
from pathlib import Path


class BellSound:
    def __init__(self):
        self.rate = 22050
        self.seconds = 6.0
        self.strokes = [stroke * 0.62 for stroke in range(8)]
        self.pitch = 520.0
        self.partials = (0.5, 0.45, 1.2), (1.0, 1.0, 2.2), (1.19, 0.55, 2.8), (1.5, 0.35, 3.4), (2.0, 0.60, 4.0), (2.74, 0.28, 6.0), (3.76, 0.18, 9.0)

    def stroke(self, since):
        if since < 0:
            return 0.0
        attack = min(1.0, since / 0.003)
        return attack * sum(share * math.exp(-fading * since) * math.sin(2 * math.pi * self.pitch * ratio * since) for ratio, share, fading in self.partials)

    def save(self, path):
        values = [sum(self.stroke(step / self.rate - start) for start in self.strokes) for step in range(int(self.rate * self.seconds))]
        loudest = max(abs(value) for value in values)
        ending = [min(1.0, (self.seconds - step / self.rate) / 0.5) for step in range(len(values))]
        samples = array.array("h", (int(24000 * value / loudest * fade) for value, fade in zip(values, ending)))
        with wave.open(str(path), "wb") as sound:
            sound.setnchannels(1)
            sound.setsampwidth(2)
            sound.setframerate(self.rate)
            sound.writeframes(samples.tobytes())


if __name__ == "__main__":
    BellSound().save(Path(__file__).resolve().parent / "resources" / "bell.wav")
