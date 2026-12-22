from game.conversation import Line
from game.plot import Plot
from game.voice import Voice


class SecretTalk:
    def __init__(self, couple, deed, clue, lesson, lines):
        self.couple = couple
        self.deed, self.clue, self.lesson = deed, clue, lesson
        self.lines = lines
        self.heard = 0

    @property
    def finished(self):
        return self.heard >= len(self.lines)

    @property
    def place(self):
        first, second = self.couple.people
        return (first.place + second.place) / 2


class Eavesdropping(Plot):
    def __init__(self, mission, talks):
        self.mission, self.talks = mission, talks
        self.nearest, self.farthest, self.losing_distance = 1.9, 5.0, 6.5
        self.points = 20
        self.letters_read, self.shortest_line, self.breath = 14.0, 3.0, 0.6
        self.voice = Voice(mission.app.loader)
        self.current = None
        self.time_left = 0.0
        self.warned = False
        self.settling_in = 7.5
        self.grey = 0.22, 0.22, 0.24, 0.85

    @property
    def overheard(self):
        return sum(talk.finished for talk in self.talks)

    @property
    def all_heard(self):
        return self.overheard == len(self.talks)

    def distance_to(self, talk):
        return (talk.place - self.mission.hero.place).getXy().length()

    @property
    def possible(self):
        mission = self.mission
        place = mission.hero.place
        return mission.hero.alive and not mission.masquerade.alarm_raised and 0.0 < place.x < 48.0 and 0.0 < place.y < 12.0

    def advance(self, dt, intent):
        if self.mission.plot.holds_player:
            if self.current:
                self.stop_listening()
            return
        if self.current:
            self.listen(dt)
        elif self.possible:
            self.settling_in -= dt
            if self.settling_in <= 0:
                self.look_for_talk()

    def caption(self, words, seconds):
        self.mission.tell(words, seconds, self.grey)

    def look_for_talk(self):
        waiting = [talk for talk in self.talks if not talk.finished]
        talk = min(waiting, key=self.distance_to, default=None)
        if not talk:
            return
        distance = self.distance_to(talk)
        if distance < self.nearest and not self.warned:
            self.warned = True
            self.caption("They notice you and fall silent. Step back a little, and look at something else.", 5.0)
        elif self.nearest < distance < self.farthest:
            self.current = talk
            talk.couple.secretive = True
            self.speak()

    def speak(self):
        line = self.current.lines[self.current.heard]
        self.time_left = max(self.shortest_line, len(line.text) / self.letters_read) + self.breath
        lying = "     (Truthsight: a lie)" if line.lie and self.mission.app.sheet.graft_rank("Truthsight") else ""
        self.caption(f"{line.speaker}: {line.text}{lying}", self.time_left)
        self.voice.speak(line)
        speaker = next((person for person in self.current.couple.people if person.character.title == line.speaker), None)
        if speaker and line.gesture:
            speaker.character.perform(line.gesture)

    def listen(self, dt):
        distance = self.distance_to(self.current)
        if not self.possible:
            self.stop_listening()
            return
        if distance < self.nearest:
            self.stop_listening()
            self.caption("They notice you and fall silent. Step back a little.", 4.0)
            return
        if distance > self.losing_distance:
            self.stop_listening()
            self.caption("You can't hear them from here.", 3.0)
            return
        self.time_left -= dt
        if self.time_left > 0:
            return
        self.current.heard += 1
        if self.current.finished:
            self.learn(self.current)
            self.stop_listening()
        else:
            self.speak()

    def learn(self, talk):
        self.mission.app.story[talk.clue] = True
        self.mission.experience.earn(talk.deed, self.points)
        self.caption(talk.lesson, 6.0)

    def stop_listening(self):
        self.current.couple.secretive = False
        self.current = None
        self.voice.stop()

    def show(self):
        self.voice.resume()

    def hide(self):
        self.voice.pause()

    def remove(self):
        self.voice.stop()


class SecretLines:
    def __init__(self):
        self.lord, self.lady = "Masked lord", "Masked lady"
        self.envoy, self.synod = "Envoy of the Gilded Hand", "Synod of the Veil"

    def study_key(self):
        return [
            Line(self.lady, "They say the Duke has not opened a letter in front of his wife for three years.", "whisper", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            Line(self.lord, "He opens them in the study, behind the oak door in the hall. Nobody else goes in. Not even to dust.", "talk", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            Line(self.lady, "Then who keeps the key?", "titter", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            Line(self.lord, "He does. On his own belt, next to his sword. He sleeps with it.", "whisper", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            Line(self.lady, "Poor Duchess.", "titter", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
        ]

    def both_sides(self):
        return [
            Line(self.envoy, "Forty crates to the Unbound before the thaw. And eighty to the Crown, to hunt them with.", "offer_bargain", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            Line(self.synod, "You sell to rebels? In my hearing?", "decree", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            Line(self.envoy, "The Hand has sold to both of you since your grandfather's day. Did you think the war paid for itself?", "weigh_price", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            Line(self.synod, "The Synod was never told of this.", "whisper", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3", lie=True),
            Line(self.envoy, "The Synod signed for it. Your seal is in the Duke's roster, with all the others.", "talk", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
        ]

    def ninth_bell(self):
        return [
            Line(self.lord, "Another letter came. The same grey wax. Signed 'The Ninth Bell'.", "whisper", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            Line(self.lady, "There are only eight bells in Esk.", "talk", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            Line(self.lord, "That is the joke. Somebody inside the Order is writing down what the Synod does. All of it.", "whisper", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            Line(self.lady, "Does the Duke know who?", "whisper", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            Line(self.lord, "He knows one thing. The Ninth Bell will be here tonight, behind a mask.", "talk", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
        ]
