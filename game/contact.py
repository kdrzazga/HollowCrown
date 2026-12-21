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
        self.met = False
        self.watching_distance = 6.0
        self.usable = Usable(f"E     talk to {self.name}", partner.place + Vec3(0, 0, 1.2), self.start)
        self.usable.reach = 2.4
        self.usable.half_angle = 40.0
        self.answer = None
        partner.appear()

    def start(self):
        self.begin(self.returning if self.met else self.greeting, self.questions)
        self.met = True
        self.stage = self.listen

    @property
    def questions(self):
        return [*self.topics, self.farewell[0]]

    def advance(self, dt, intent):
        player = self.mission.player.body.getPos()
        near = (self.partner.place - player).length() < self.watching_distance
        self.partner.advance(dt, player if near else None)
        self.stage(dt, intent)

    def listen(self, dt, intent):
        choice = self.converse(dt, intent)
        if choice is None:
            return
        self.answer = choice
        self.begin(self.topics.get(choice) or self.farewell[1], () if choice == self.farewell[0] else self.questions)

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
        self.stub = "acts/act1/ravenmoor_abbey/resources/disturb.mp3"

    def say(self, speaker, text, gesture=None):
        return Line(speaker, text, gesture, mp3=self.stub)

    def ilsen(self):
        monk = "Brother Ilsen"
        greeting = [
            self.say(monk, "Iron on the stones, and a heavy step. A Warden's step.", "listen"),
            self.say(self.knight, "You can't see me. How do you know?"),
            self.say(monk, "The ley-iron hums in you, child. Louder than in any Warden I have met.", "touch_graft"),
            self.say(monk, "I am Ilsen. The Church took my eyes. It left me my memory of every tunnel under Esk."),
        ]
        returning = [self.say(monk, "The humming Warden again. What do the tunnels owe you today?", "listen")]
        topics = {
            "What tunnels?": [
                self.say(monk, "Esk stands on three older cities. Crypts, cisterns, smugglers' cuts, the old mint.", "read_runes"),
                self.say(monk, "I drew them all by touch, before the Church closed the catacombs.", "offer_map"),
            ],
            "Who is dying down there?": [
                self.say(monk, "The catacombs fill with the dead again. Fresh dead, turned to ash in days, not years.", "warn"),
                self.say(monk, "The Greying does not work so fast. Unless someone helps it."),
            ],
            "Can you guide me?": [
                self.say(monk, "Not yet. A blind man who leads a hunted Warden underground does not live long."),
                self.say(monk, "Prove you are not the Order's hound, and my maps are yours.", "offer_map"),
            ],
        }
        farewell = ("I'll come back, Brother.", [self.say(monk, "Mind the stairs. They have eaten wiser men than you.")])
        return greeting, returning, topics, farewell

    def tessaly(self):
        thief = "Tessaly Ruhn"
        greeting = [
            self.say(thief, "Don't stand there like a statue, Warden. You'll scare off my customers.", "check_street"),
            self.say(self.knight, "Your customers?"),
            self.say(thief, "Tessaly Ruhn. Seals, passes, writs, a dead man's will. Paper opens more doors than any sword.", "show_seals"),
        ]
        returning = [self.say(thief, "Back again? Either you need paper, or you like my face.", "shrug")]
        topics = {
            "Can you get me through the city?": [
                self.say(thief, "A pass with the right seal walks you past any gate in Esk.", "show_pass"),
                self.say(thief, "A Warden's face on the wanted boards needs a better pass than most. That costs."),
            ],
            "What do you want?": [
                self.say(thief, "Papers. Locked in the Chancery, behind clerks, guards and two doors I can't open.", "count_favours"),
                self.say(thief, "You bring them out, I make you whoever you want to be."),
            ],
            "Why help a hunted man?": [
                self.say(thief, "Because the Order hunts you. Anyone they want dead is worth knowing.", "shrug"),
            ],
        }
        farewell = ("Keep your seals ready.", [self.say(thief, "Keep your head down. Your face is worth more than you are.", "check_street")])
        return greeting, returning, topics, farewell

    def oduvar(self):
        smith = "Master Oduvar"
        greeting = [
            self.say(smith, "Ha! A Crown Graft walking into my forge on its own two legs.", "laugh"),
            self.say(self.knight, "You know what I carry?"),
            self.say(smith, "I know iron when I see it. Spine and skull, the full lattice. Nobody survives that.", "inspect"),
            self.say(smith, "Oduvar. I put grafts in people the Order says may not have them. And I take things out."),
        ]
        returning = [self.say(smith, "My favourite walking miracle. Come to be cut open?", "test_tools")]
        topics = {
            "Can you remove a kill-rune?": [
                self.say(smith, "I have cut out dozens. A hedge-graft's rune comes out like a splinter.", "operate"),
                self.say(smith, "A Crown Graft's rune sits in the skull. That is not a splinter. That is a price.", "name_price"),
            ],
            "My kill-rune was spoken. I lived.": [
                self.say(smith, "Then whoever carved you did not want you to die by a word.", "inspect"),
                self.say(smith, "Let me look at the rune one day. I would give a year's coin to read that hand."),
            ],
            "Can you make me stronger?": [
                self.say(smith, "Black-market iron, black-market prices. Bring ley-iron and silver, and I'll wake what sleeps in you.", "name_price"),
            ],
        }
        farewell = ("Not today, smith.", [self.say(smith, "The forge stays hot. Your skull will keep.", "laugh")])
        return greeting, returning, topics, farewell
