from game.conversation import Line
from game.talk import TalkPlot
from game.voice import Voice


class Meeting(TalkPlot):
    def __init__(self, mission, caelan, koobah, house_entry):
        super().__init__(mission, caelan)
        self.caelan, self.koobah = caelan, koobah
        self.house_entry = house_entry
        self.younger, self.older = "Ser Aldren Vey", "Caelan Vey"
        self.talking_distance = 4.5
        self.brotherly_distance = 2.1
        self.leaving_distance = 5.0
        self.running_distance, self.greeting_distance, self.whispering_distance = 5.0, 5.0, 1.5
        self.entered_distance = 1.3
        self.greeting = Line(self.older, "Hello, Koobah.")
        self.voice = Voice(mission.app.loader)
        self.gestures = "talk", "give_directions"
        self.next_gesture = 0
        self.parted = False
        self.stage = self.wait_for_brother
        self.caelan.appear()

    @property
    def brother(self):
        return self.mission.player.body.getPos()

    def opening_lines(self):
        return [
            Line(self.older, "Aldren! You are late, younger brother. Mother would have sent me out with a lantern."),
            Line(self.younger, "You tell me so, older brother. I remember nothing of her, Caelan. Only your stories."
                 , mp3='acts/act1/tollhouse/resources/meet-y1.mp3'),
            Line(self.older, "Then I will keep telling them. Three years we have served side by side, Aldren, and you still forget to eat before a fight."),
            Line(self.younger, "Three years, Caelan, and you still talk before one.", mp3='acts/act1/tollhouse/resources/meet-y2.mp3'),
            *self.fisherwoman_lines(),
            Line(self.older, "And today? What does the Order want from you here, Aldren?"),
            Line(self.younger, "It's secret. You know the procedures.", mp3='acts/act1/tollhouse/resources/meet-y3.mp3'),
            Line(self.older, "I do. I taught you half of them. Go, then, and come back in one piece, younger brother."),
        ]

    def fisherwoman_lines(self):
        if self.mission.app.story.get("fisherwoman") == "freed":
            return [
                Line(self.older, "One thing is strange, Aldren. Eighteen rebels on the harbour, and nobody to lead them. They say it is an old fisherwoman. Was she not there?"),
                Line(self.younger, "I saw fishermen and coopers, older brother. No one else."),
                Line(self.older, "Weird. Well. The sea is big."),
            ]
        return [
            Line(self.older, "Your old fisherwoman, Aldren. They questioned her for two nights and learned nothing. On the third morning her cell was empty."),
            Line(self.younger, "Empty? Who had the keys, Caelan?"),
            Line(self.older, "Half the garrison, younger brother. Nobody saw a thing."),
        ]

    def advance(self, dt, intent):
        super().advance(dt, intent)
        if self.caelan.present and (self.house_entry - self.brother).length() < self.entered_distance:
            self.part()

    def part(self):
        self.parted = True
        self.caelan.leave()
        self.koobah.leave()
        self.voice.stop()
        self.stage = self.rest

    def wait_for_brother(self, dt, intent):
        self.caelan.advance(dt, self.brother)
        if self.mission.app.story.get("brothers_talked"):
            self.stage = self.watch_him_leave
        elif self.ready_to_talk:
            self.begin(self.opening_lines())
            self.stage = self.talk

    def talk(self, dt, intent):
        self.approach(self.caelan, self.brother, self.brotherly_distance, dt)
        self.converse(dt, intent)
        if self.conversation.finished:
            self.mission.app.story["brothers_talked"] = True
            self.end_talk()
            self.mission.tell(self.mission.help_text, self.mission.help_seconds)
            self.stage = self.watch_him_leave

    def watch_him_leave(self, dt, intent):
        self.caelan.move("idle")
        self.caelan.advance(dt, self.brother)
        if self.caelan.distance_to(self.brother) > self.leaving_distance:
            self.koobah.appear()
            self.stage = self.await_koobah

    def await_koobah(self, dt, intent):
        self.caelan.advance(dt, self.koobah.place)
        self.approach(self.koobah, self.caelan.place, self.whispering_distance, dt)
        if self.koobah.distance_to(self.caelan.place) < self.greeting_distance:
            self.mission.tell(f"{self.greeting.speaker}: {self.greeting.text}")
            self.voice.speak(self.greeting)
            self.stage = self.whisper

    def whisper(self, dt, intent):
        self.caelan.advance(dt, self.koobah.place)
        if not self.approach(self.koobah, self.caelan.place, self.whispering_distance, dt):
            self.keep_talking(self.koobah.character)

    def keep_talking(self, speaker):
        if not speaker.gesture:
            speaker.perform(self.gestures[self.next_gesture])
            self.next_gesture = (self.next_gesture + 1) % len(self.gestures)

    def approach(self, person, place, nearest, dt):
        distance = person.distance_to(place)
        moving = distance > nearest
        person.move(("run" if distance > self.running_distance else "walk") if moving else "idle")
        person.advance(dt, place)
        return moving

    def show(self):
        super().show()
        self.voice.resume()

    def hide(self):
        super().hide()
        self.voice.pause()

    def remove(self):
        super().remove()
        self.voice.stop()
        self.caelan.remove()
        self.koobah.remove()
