from game.controls import Intent
from game.conversation import Line
from game.usable import Usable

from acts.act3.deepvault.parley import Parley


class VeilGate(Parley):
    def __init__(self, mission, seat, guards, bars):
        super().__init__(mission, seat, "E     speak to the Synod's envoy")
        self.seat, self.guards, self.bars = seat, guards, bars
        self.name, self.knight = "The eighth seat", "Ser Aldren Vey"
        self.persuaded, self.word_spoken = False, False
        self.persuading_points, self.storming_points = 40, 20
        self.winch = Usable("E     turn the winch", mission.level.marker("Winch").getPos(mission.level.root), self.turn_winch)
        self.winch.reach = 1.9
        seat.appear()

    @property
    def usables(self):
        return [self.usable, self.winch]

    @property
    def standing(self):
        return [guard for guard in self.guards if guard.alive]

    @property
    def alarmed(self):
        return any(guard.alarmed for guard in self.standing)

    def advance(self, dt, intent):
        self.bars.advance(dt)
        hero = self.mission.hero
        self.seat.advance(dt, hero.place if self.seat.distance_to(hero.place) < 9.0 else None)
        self.usable.available = not self.alarmed and not self.bars.rising and not self.holds_player
        self.winch.available = not self.bars.rising
        if self.alarmed and not self.persuaded:
            self.call_to_arms()
        self.stage(dt, intent)

    def call_to_arms(self):
        for guard in self.standing:
            guard.alarmed = True
        if not self.word_spoken:
            self.word_spoken = True
            self.seat.character.perform("speak_rune")
            self.mission.tell("The eighth seat closes a fist and speaks the kill-rune. Aldren's heart goes on beating.", 7.0)
        elif not self.seat.character.gesture:
            self.seat.character.perform("cower")

    def turn_winch(self):
        if self.standing and not self.persuaded:
            self.call_to_arms()
        self.raise_bars()

    def raise_bars(self):
        self.bars.rising = True
        if not self.standing:
            self.mission.experience.earn("The Veil's guard broken", self.storming_points)

    def greeting(self):
        if not self.standing:
            return [Line(self.name, "Enough. Enough! What do you want?", "cower", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3")]
        if self.met:
            return [Line(self.name, "You are still standing on the wrong side of the bars.", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3")]
        return [
            Line(self.name, "Lower your blades. He belongs to us. Welcome home, Aldren.", "bless", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            Line(self.knight, "I have never been here.", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            Line(self.name, "The iron in your spine has. For three hundred years it lay behind this gate, and it is asking for you.", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            Line(self.name, "One gate, Aldren, and we are the ones who open it. That is what you were grown for.", "decree", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
        ]

    def answers(self):
        if not self.standing:
            return {"Open the gate.": ([Line(self.name, "Take it. Take all of it. It never once spoke to me.", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3")], self.raise_bars)}
        story, sheet = self.mission.app.story, self.mission.app.sheet
        replies = {}
        if story.get("synod_roster"):
            replies["I have the roster. I know the name under the veil."] = (self.unveiled(), self.demand_weapons)
        if sheet.rank("Tongue"):
            replies["Nobody chains a god's own voice. Ask it yourself."] = (self.doubting(), self.demand_weapons)
        replies["Out of my way."] = ([Line(self.name, "Then we shall carry in what is left.", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3")], self.call_to_arms)
        replies["Wait."] = ([Line(self.name, "We have waited three centuries. Don't be long.", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3")], None)
        return replies

    def unveiled(self):
        return [
            Line(self.knight, "Eighth seat. The mines. Twice a year the Gilded Hand pays you, and twice a year it pays the rebels who kill your men.", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            Line(self.name, "Speak quietly.", "whisper", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            Line(self.knight, "These Wardens have brothers in the capital. Shall I read them the page with the nine wells?", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            Line(self.name, "Enough. You may go in. Alone, and on my terms.", "decree", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
        ]

    def doubting(self):
        return [
            Line(self.knight, "You have guarded it all your life. Has it ever said one word to you?", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            Line(self.name, "No.", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            Line(self.knight, "It is speaking now. It says you should open the gate.", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            Line(self.name, "Then you shall go to it. But not like this.", "decree", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
        ]

    def demand_weapons(self):
        demand = [
            Line(self.name, "Kneel. Nobody walks upright to the bones of a god.", "decree", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            Line(self.name, "And lay down your weapons. All of them. Keep your armour, it will not help you down there.", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
        ]
        kneeling = [
            Line(self.knight, "I knelt to the king with less in my way.", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            Line(self.name, "The blade. The bow. And whatever is ticking on your belt.", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            Line(self.knight, "Take care of the sword. It was the only honest thing they gave me.", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            Line(self.name, "Rise, vessel. Raise the bars!", "bless", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
        ]
        refusing = [Line(self.name, "Then you go in as a corpse. The iron will not mind.", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3")]
        self.offer(demand, {"Kneel and lay down the weapons.": (kneeling, self.lay_down_weapons), "I kneel to nobody. The weapons stay.": (refusing, self.call_to_arms)})

    def lay_down_weapons(self):
        self.mission.hero.surrender_weapons()
        self.mission.bombs.surrender()
        self.stand_aside()

    def player_intent(self, intent):
        if not self.holds_player:
            return intent
        return Intent(crouched=self.stage == self.finish and self.consequence == self.lay_down_weapons)

    def stand_aside(self):
        self.persuaded = True
        for guard in self.guards:
            guard.persuaded = True
        self.mission.experience.earn("The eighth seat gave way", self.persuading_points)
        self.raise_bars()
        self.mission.tell("The bars of the first mine rise. Aldren goes in with empty hands.", 6.0)

    def remove(self):
        super().remove()
        self.seat.remove()
