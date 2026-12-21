from game.conversation import Line


class ReunionLines:
    def __init__(self):
        self.knight, self.brother, self.voice = "Ser Aldren Vey", "Caelan Vey", "A voice from nowhere"
        self.kill_rune = "Every graft has a kill-rune, little brother. The Order can stop your heart with one word. They just activated mine."

    def opening(self):
        return [
            Line(self.knight, "Caelan? You? Here?", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            Line(self.brother, "Who were you supposed to meet?", "sit_talk", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            Line(self.knight, "I'm hunting the Unbounded leader.", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            Line(self.brother, "So you found him.", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            Line(self.brother, "Yes. I lead the resistance. I am head of the Unbounded.", "sit_talk", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
        ]

    def arrest(self):
        return [
            Line(self.knight, "I have my orders, Caelan. You are coming with me.", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            Line(self.brother, "You saw the beds, little brother. You know what those crates were for.", "sit_talk", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            Line(self.knight, "Then tell it to the Order. I will see that they listen.", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            Line(self.brother, "They won't. But I will not fight you. Lead the way.", "sit_talk", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
        ]

    def escape(self):
        return [
            Line(self.knight, "I was sent to kill you. I won't do it. Get up, you are leaving.", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            Line(self.brother, "If you let me go, they will hunt you too, little brother.", "sit_talk", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            Line(self.knight, "Let them. Is there a way out that nobody watches?", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            Line(self.brother, "Under the church. Through the crypt and the old drain. Go ahead, I am right behind you.", "sit_talk", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
        ]

    def fire(self):
        return [
            Line(self.brother, "Smoke. Your Order has set the abbey on fire.", "break_out", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            Line(self.knight, "It must have been Mara. She would not walk through the gate. She was waiting for this, and nobody told me.", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
        ]

    def plan(self):
        return [
            Line(self.brother, "So they know where I am. Next they will speak the word that stops my heart.", "sit_talk", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            Line(self.knight, "I read of a cell behind the crypt. The monks lined it with lead, and no word is heard inside.", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            Line(self.brother, "Then run, little brother.", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
        ]

    def death(self, last_words):
        return [
            Line(self.voice, "One word, in a tongue you do not know.", "drop_to_knees", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            Line(self.knight, "Caelan! What is it?", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            Line(self.brother, self.kill_rune, mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            Line(self.knight, "But you tore your grafts out!", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            Line(self.brother, "The iron, yes. The rune goes deeper.", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            Line(self.brother, last_words, mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            Line(self.knight, "Caelan!", "fall_to_rune", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
        ]

    def rescue(self):
        return [
            Line(self.voice, "Far above, one word is spoken. It dies in the lead.", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            Line(self.brother, self.kill_rune, mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            Line(self.brother, "And I felt nothing.", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            Line(self.knight, "Then let them believe you are dead. Stay here until the fire is out.", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            Line(self.brother, "And you? You still carry your graft.", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            Line(self.knight, "I will go out first.", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
        ]

    def failed_rune(self, farewell):
        return [
            Line(self.voice, "The same word again. This time it is meant for you.", "strike_knight", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            Line(self.knight, "My heart...", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            Line(self.knight, "It still beats. They spoke the word, and it still beats.", "rune_dies", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            Line(self.knight, farewell, mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
        ]
