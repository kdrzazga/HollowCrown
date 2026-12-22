from panda3d.core import Vec3

from game.conversation import Line
from game.talk import TalkPlot
from game.usable import Usable


class Contact(TalkPlot):
    def __init__(self, mission, partner, greeting, returning, topics, farewell):
        super().__init__(mission, partner)
        self.name = partner.character.title
        self.greeting = greeting
        self.returning = returning
        self.topics = topics
        self.farewell = farewell
        self.decisions, self.replies, self.consequences = {}, {}, {}
        self.partings = {farewell[0]}
        self.asked_once = {
            "Why do people kill each other in the street?",
            "Can you get me through the city?",
            "What tunnels?",
            "Who is dying down there?",
        }
        self.news = []
        self.led = False
        self.met = False
        self.watching_distance = 6.0
        self.usable = Usable(f"E     talk to {self.name}", partner.place + Vec3(0, 0, 1.2), self.start)
        self.usable.reach = 2.4
        self.usable.half_angle = 40.0
        self.answer = None
        partner.appear()

    def start(self):
        self.begin([*self.news, *(self.returning if self.met else self.greeting)], self.questions)
        self.news = []
        self.met = True
        self.stage = self.listen

    @property
    def questions(self):
        return [*self.topics, self.farewell[0]]

    def advance(self, dt, intent):
        player = self.mission.player.body.getPos()
        near = (self.partner.place - player).length() < self.watching_distance
        if not self.led:
            self.partner.advance(dt, player if near else None)
        self.stage(dt, intent)

    def listen(self, dt, intent):
        choice = self.converse(dt, intent)
        if choice is None:
            return
        self.answer = choice
        lines = self.topics.get(choice) or self.replies.get(choice) or self.farewell[1]
        if choice in self.asked_once:
            self.topics.pop(choice, None)
        if choice in self.consequences:
            self.consequences[choice]()
        self.begin(lines, () if choice in self.partings else self.decisions.get(choice) or self.questions)

    def player_intent(self, intent):
        intent = super().player_intent(intent)
        if self.conversation and self.conversation.finished:
            self.end_talk()
            self.usable.available = True
            self.stage = self.rest
        return intent

    def remove(self):
        super().remove()
        self.partner.remove()


class ContactLines:
    def __init__(self):
        self.knight = "Ser Aldren Vey"

    def say(self, speaker, text, gesture=None, mp3=None):
        return Line(speaker, text, gesture, mp3=mp3)

    def ilsen(self):
        monk = "Brother Ilsen"
        greeting = [
            self.say(monk, "Iron on the stones, and a heavy step. A Warden's step.", "listen", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            self.say(self.knight, "You can't see me. How do you know?", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            self.say(monk, "The ley-iron hums in you, child. Louder than in any Warden I have met.", "touch_graft", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            self.say(monk, "I am Ilsen. The Church took my eyes. It left me my memory of every tunnel under Esk.", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
        ]
        returning = [self.say(monk, "The humming Warden again. What do the tunnels owe you today?", "listen", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3")]
        topics = {
            "What tunnels?": [
                self.say(monk, "Esk stands on three older cities. Crypts, cisterns, smugglers' cuts, the old mint.", "read_runes", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
                self.say(monk, "I drew them all by touch, before the Church closed the catacombs.", "offer_map", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            ],
            "Who is dying down there?": [
                self.say(monk, "The catacombs fill with the dead again. Fresh dead, turned to ash in days, not years.", "warn", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
                self.say(monk, "The Greying does not work so fast. Unless someone helps it.", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            ],
            "Can you guide me?": [
                self.say(monk, "Not yet. A blind man who leads a hunted Warden underground does not live long.", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
                self.say(monk, "Prove you are not the Order's hound, and my maps are yours.", "offer_map", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            ],
        }
        farewell = ("I'll come back, Brother.", [self.say(monk, "Mind the stairs. They have eaten wiser men than you.", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3")])
        return greeting, returning, topics, farewell

    def tessaly(self):
        thief = "Tessaly Ruhn"
        greeting = [
            self.say(thief, "Don't stand there like a statue, Warden. You'll scare off my customers.", "check_street", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            self.say(self.knight, "Your customers?", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            self.say(thief, "Tessaly Ruhn. Seals, passes, writs, a dead man's will. Paper opens more doors than any sword.", "show_seals", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
        ]
        returning = [self.say(thief, "Back again? Either you need paper, or you like my face.", "shrug", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3")]
        topics = {
            "Can you get me through the city?": [
                self.say(thief, "A pass with the right seal walks you past any gate in Esk.", "show_pass", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
                self.say(thief, "A Warden's face on the wanted boards needs a better pass than most. That costs.", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            ],
            "What do you want?": [
                self.say(thief, "Papers. Locked in the Archive's house next door, behind clerks, guards and two doors I can't open.", "count_favours", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
                self.say(thief, "You bring them out, I make you whoever you want to be.", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            ],
            "Why help a hunted man?": [
                self.say(thief, "Because the Order hunts you. Anyone they want dead is worth knowing.", "shrug", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            ],
        }
        farewell = ("Keep your seals ready.", [self.say(thief, "Keep your head down. Your face is worth more than you are.", "check_street", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3")])
        return greeting, returning, topics, farewell

    def oduvar(self):
        smith = "Master Oduvar"
        greeting = [
            self.say(smith, "Ha! A Crown Graft walking into my forge on its own two legs.", "laugh", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            self.say(self.knight, "You know what I carry?", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            self.say(smith, "I know iron when I see it. Spine and skull, the full lattice. Nobody survives that.", "inspect", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            self.say(smith, "Oduvar. I put grafts in people the Order says may not have them. And I take things out.", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
        ]
        returning = [self.say(smith, "My favourite walking miracle. Come to be cut open?", "test_tools", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3")]
        topics = {
            "Can you remove a kill-rune?": [
                self.say(smith, "I have cut out dozens. A hedge-graft's rune comes out like a splinter.", "operate", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
                self.say(smith, "A Crown Graft's rune sits in the skull. That is not a splinter. That is a price.", "name_price", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            ],
            "My kill-rune was spoken. I lived.": [
                self.say(smith, "Then whoever carved you did not want you to die by a word.", "inspect", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
                self.say(smith, "Let me look at the rune one day. I would give a year's coin to read that hand.", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            ],
            "Can you make me stronger?": [
                self.say(smith, "Black-market iron, black-market prices. Bring ley-iron and silver, and I'll wake what sleeps in you.", "name_price", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            ],
        }
        farewell = ("Not today, smith.", [self.say(smith, "The forge stays hot. Your skull will keep.", "laugh", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3")])
        return greeting, returning, topics, farewell

    def street_fights(self):
        question = "Why do people kill each other in the street?"
        return [
            {question: [self.say("Brother Ilsen", "It's a dangerous place, and guards don't care. They only protect government buildings.", "warn", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3")]},
            {question: [self.say("Tessaly Ruhn", "It's a dangerous place, and guards don't care. They only protect government buildings.", "check_street", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3")]},
            {question: [self.say("Master Oduvar", "It's a dangerous place, and guards don't care. They only protect government buildings.", "name_price", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3")]},
        ]
