from panda3d.core import Vec3

from game.conversation import Line
from game.cut_scene import CutScene, Shot


class OpeningLines:
    def __init__(self, story):
        self.story = story
        self.gunnar, self.mara, self.knight = "Ser Gunnar Hollis", "Ser Mara Venn", "Ser Aldren Vey"

    @property
    def caelan_alive(self):
        return self.story.get("caelan") == "alive"

    @property
    def caelan_turned_in(self):
        return self.story.get("caelan_choice", "captured") == "captured"

    def say(self, speaker, text, gesture=None, mp3=None):
        return Line(speaker, text, gesture, mp3)

    def hunters(self):
        choice = ["He was sent to bring his brother in, and he did as he was told. Almost."
            , "acts/act1/ravenmoor_abbey/resources/disturb.mp3"] if self.caelan_turned_in \
            else ["He was sent to bring his brother in. He helped him run instead."
            , "acts/act1/ravenmoor_abbey/resources/disturb.mp3"]

        body = ["The word was spoken. And yet we never found Caelan's body in the ashes."
            , "acts/act1/ravenmoor_abbey/resources/disturb.mp3"] if self.caelan_alive \
            else ["The word was spoken. Caelan Vey died on his knees in the cloister."
            , "acts/act1/ravenmoor_abbey/resources/disturb.mp3"]

        return [
            self.say(self.gunnar, "Ravenmoor. Still smoking.", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            self.say(self.mara, "I lit it myself. Three bolts on the roof, on the Order's command. Burn the nest and let the word do the rest."
                     , mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            self.say(self.mara, body[0], mp3=body[1]),
            self.say(self.gunnar, "Two brothers, both Wardens, both traitors. The Order breeds them poorly these days."
                     , mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            self.say(self.mara, choice[0], mp3=choice[1]),
            self.say(self.gunnar, "His own kill-rune was spoken too. I heard the Synod's man say it.", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            self.say(self.mara, "And Aldren Vey walked out of the smoke alive. No rune has ever failed before, Gunnar."
                     , "call_out", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            self.say(self.gunnar, "Then I will stop his heart the old way. With iron.", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            self.say(self.mara, "He was seen on the north road. Towards Lower Esk.", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            self.say(self.gunnar, "Esk. Thieves, smugglers and the dying. He will fit right in.", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            self.say(self.mara, "Bring him in alive if you can. I want to know why the word failed.", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            self.say(self.gunnar, "And if I can't?", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            self.say(self.mara, "Then bring me his skull. The rune is in it.", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
        ]

    def arrival(self):
        if self.caelan_alive:
            brother = [
                self.say(self.knight, "Caelan is alive, behind the lead, and the Order counts him among the dead.", mp3="acts/act2/lower_esk/resources/knight1.mp3"),
                self.say(self.knight, "As long as they believe it, he is safe. I must not lead them to him. Not by a word, not by a footprint.", mp3="acts/act2/lower_esk/resources/knight2.mp3"),
            ]
        elif self.caelan_turned_in:
            brother = [
                self.say(self.knight, "I was bringing him in. I would have handed my own brother to the people who killed him.", mp3="acts/act2/lower_esk/resources/knight3.mp3"),
                self.say(self.knight, "I can't undo that. But I can make sure he did not die for nothing.", mp3="acts/act2/lower_esk/resources/knight4.mp3"),
            ]
        else:
            brother = [
                self.say(self.knight, "I tried to get him out. One word, and he was gone. I was too slow.", mp3="acts/act2/lower_esk/resources/knight5.mp3"),
                self.say(self.knight, "I can't bring him back. But I can finish what he started.", mp3="acts/act2/lower_esk/resources/knight6.mp3"),
            ]
        return [
            self.say(self.knight, "Lower Esk. Taverns, guilds and catacombs, and nobody asks a stranger his name.", mp3="acts/act2/lower_esk/resources/knight7.mp3"),
            self.say(self.knight, "They say the Greying is worst here. If someone made it, the trail starts in these streets.", mp3="acts/act2/lower_esk/resources/knight8.mp3"),
            *brother,
            self.say(self.knight, "Somewhere in this city is the answer. And maybe someone who knows why my heart is still beating.", mp3="acts/act2/lower_esk/resources/knight9.mp3"),
        ]


class Opening:
    def __init__(self, mission, gunnar, mara):
        self.mission = mission
        self.lines = OpeningLines(mission.app.story)
        self.ruin = mission.level.marker("Gunnar").getPos(mission.level.root)
        hunters = self.lines.hunters()
        self.hunters = CutScene(mission, hunters, self.hunter_shots(hunters, gunnar, mara), {self.lines.gunnar: gunnar, self.lines.mara: mara}, lambda: True)
        arrival = self.lines.arrival()
        self.arrival = CutScene(mission, arrival, self.arrival_shots(arrival), {}, lambda: self.hunters.finished, mission.level.marker("ArrivalEnd").getPos(mission.level.root))

    def hunter_shots(self, lines, gunnar, mara):
        middle = (gunnar.place + mara.place) / 2
        wide = Shot(middle + Vec3(0.4, -7.5, 1.9), middle + Vec3(0, 2.0, 1.6))
        on_gunnar = Shot(mara.place + Vec3(2.6, -1.6, 1.75), gunnar.place + Vec3(0, 0, 2.0))
        on_mara = Shot(gunnar.place + Vec3(-2.4, 1.4, 1.95), mara.place + Vec3(0, 0, 1.75))
        speaking = {self.lines.gunnar: on_gunnar, self.lines.mara: on_mara}
        return [wide, *(speaking[line.speaker] for line in lines[1:-1]), wide]

    def arrival_shots(self, lines):
        walking_in = Shot((1.4, 3.4, 1.7), (0, 0, 1.5), beside_player=True)
        towards_gate = Shot((0.55, -2.6, 1.95), (0, 9.0, 2.6), beside_player=True)
        from_behind = Shot((-0.6, -3.6, 2.3), (0, 6.0, 1.7), beside_player=True)
        cycle = (walking_in, towards_gate, from_behind)
        return [cycle[index % len(cycle)] for index in range(len(lines))]
