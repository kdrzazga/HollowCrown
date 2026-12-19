from TheChoir.choir import Choir


class ChorusControl:
    def __init__(self, choir, clip):
        self.choir = choir
        self.clip = clip

    def setPlayRate(self, rate):
        for voice in self.choir.voices:
            if self.clip in voice.character.clips:
                voice.character.control(self.clip).setPlayRate(rate * self.choir.pace_share(voice, self.clip))

    def getFrame(self):
        return self.choir.leader.control(self.clip).getFrame()


class WalkingChoir(Choir):
    def __init__(self, loader, parent):
        super().__init__(loader, parent)
        self.name = "TheChoir"
        self.leader = self.voices[0].character
        self.clips = self.leader.clips
        self.stature = self.leader.stature
        self.fade_time = self.leader.fade_time
        self.gestures = ["talk", "beg", "cower"]
        self.general_speed = self.leader.general_speed
        self.set_general_speed(self.general_speed)

    def pace_share(self, voice, clip):
        own_speed = voice.character.clips[clip]["speed"] * voice.character.stature
        return self.clips[clip]["speed"] * self.stature / own_speed if own_speed else 1.0

    def control(self, clip):
        return ChorusControl(self, clip)

    def set_general_speed(self, general_speed):
        self.general_speed = general_speed
        for clip in self.clips:
            self.control(clip).setPlayRate(general_speed)

    def set_gait(self, gait):
        for voice in self.voices:
            voice.character.set_gait(gait)

    @property
    def gait(self):
        return self.leader.gait

    @property
    def ground_speed(self):
        return self.leader.ground_speed

    def advance(self, dt):
        super().advance(dt)
        self.step = self.leader.step
