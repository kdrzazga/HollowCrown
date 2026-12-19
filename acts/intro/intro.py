import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from acts.intro.logo import Logo
from acts.narration import Caption, Narration, SpokenPart


class Intro:
    def __init__(self, app):
        self.app = app
        self.resources = Path(__file__).resolve().parent / "resources"
        self.texts = {
            "intro1.mp3": (
                "For three hundred years the Kingdom of Varn has been held together by ley-iron, a blue metal mined from the bones of a dead god. "
                "When ley-iron is etched with runes and grafted into living flesh, it gives the bearer powers beyond human limits. "
                "Only the Lantern Wardens, the Crown’s holy knights, are allowed to carry these grafts."
            ),
            "intro2.mp3": (
                "Ten years ago a plague called the Greying appeared. Victims slowly calcify into living statues of ash. "
                "The Church has an elixir called Mercy that holds the disease back, but it is rare and rationed: "
                "nobles get it, and so does whoever the Church deems “worthy.”"
            ),
            "intro3.mp3": "In the slums people whisper that the Greying didn’t come from heaven. They say somebody made it.",
        }
        self.narration = Narration(
            Logo(app, self.resources / "logo.png"),
            Caption(app, self.resources / "BLKCHCRY.TTF"),
            SpokenPart(app.loader, self.resources / "intro.wav"),
            [SpokenPart(app.loader, self.resources / name, text) for name, text in self.texts.items()],
        )

    def start(self):
        self.app.taskMgr.doMethodLater(0, self.begin, "begin-intro")

    def begin(self, task):
        self.narration.start()
        return task.done

    def stop(self):
        self.app.taskMgr.remove("begin-intro")
        self.narration.stop()


if __name__ == "__main__":
    from main import HollowCrown

    HollowCrown(windowed=True).run()
