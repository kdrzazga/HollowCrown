from game.controls import Intent
from game.conversation import Conversation, Line


class Finale:
    def __init__(self, mission, leader):
        self.mission = mission
        self.leader = leader
        self.talking_distance = 2.4
        self.mourning_time = 3.0
        self.since_death = 0.0
        self.conversation = None
        self.knight, self.woman = "Ser Aldren Vey", "The Fisherwoman"
        self.arrest, self.release = "Arrest her", "Let her go"
        self.outcome = None
        self.hinted = False
        self.stage = self.wait_for_victory

    @property
    def holds_player(self):
        return self.conversation is not None

    def opening_lines(self):
        return [
            Line(self.knight, "Crates with Mercy you stole are safe now. They will be used to good cause."
                 , mp3='acts/act1/saltgate_docks/resources/finale/knight1.mp3', duration=6.168),
            Line(self.woman, "Who do you think the elixir was going to?", "ask", mp3='acts/act1/saltgate_docks/resources/finale/woman1.mp3', duration=3.288),
            Line(self.knight, "To the worthy. The Church decides who they are."
                 , mp3='acts/act1/saltgate_docks/resources/finale/knight2.mp3', duration=4.872),
            Line(self.woman, "Worthy! In my street the Greying turned nine people to ash this winter. We begged the Church for one bottle. Nobody came."
                 , "leave_knife", mp3='acts/act1/saltgate_docks/resources/finale/woman2.mp3', duration=11.592),
            Line(self.woman, "So we took it, to give to the dying. That is the whole of our heresy."
                 , "ask", mp3='acts/act1/saltgate_docks/resources/finale/woman3.mp3', duration=6.408),
            Line(self.knight, "You broke the Crown's law. Your people raised their clubs against me."
                 , mp3='acts/act1/saltgate_docks/resources/finale/knight3.mp3', duration=5.784),
            Line(self.woman, "Fishermen and coopers, boy. They stood between you and those crates because their children are sick. Now they are dead."
                 , mp3='acts/act1/saltgate_docks/resources/finale/woman4.mp3', duration=9.96),
            Line(self.woman, "Look where the crates go next, and count who drinks from them. Then tell me you are on the right side.", "ask"
                 , mp3='acts/act1/saltgate_docks/resources/finale/woman5.mp3', duration=7.968),
            Line(self.woman, "You guard a locked door and never ask who was left outside. I won't fight you. Take me, or let me go."
                 , "offer_wrists", mp3='acts/act1/saltgate_docks/resources/finale/woman6.mp3', duration=9.552),
        ]

    def closing_lines(self):
        if self.outcome == self.arrest:
            return [
                Line(self.woman, "Then take me. But keep my question, knight. It will be heavier than my chains."
                     , "offer_wrists", mp3='acts/act1/saltgate_docks/resources/finale/woman7.mp3', duration=7.704),
                Line(self.knight, "You will answer to the Crown."
                 , mp3='acts/act1/saltgate_docks/resources/finale/knight4.mp3', duration=2.664),
            ]
        return [
            Line(self.knight, "Go. Before the other Wardens come."
                 , mp3='acts/act1/saltgate_docks/resources/finale/knight5.mp3', duration=4.416),
            Line(self.woman, "The sea pays back what it is given, boy. And so do I."
                 , "thank", mp3='acts/act1/saltgate_docks/resources/finale/woman8.mp3', duration=5.424),
        ]

    def ending(self):
        if self.outcome == self.arrest:
            return "The docks are quiet, and the old fisherwoman sits in the Crown's cells.", "You arrested the rebel leader."
        return "The docks are quiet. A small boat slipped out before dawn, and you told no one.", "You let the rebel leader go."

    def advance(self, dt, intent):
        self.leader.advance(dt, self.mission.player.body.getPos())
        self.stage(dt, intent)

    def wait_for_victory(self, dt, intent):
        battle = self.mission.battle
        remaining = [rebel for rebel in battle.rebels if rebel.alive]
        if not remaining:
            self.leader.appear()
            self.mission.tell("The last rebel has fallen. An old fisherwoman is waiting on the pier.")
            self.stage = self.wait_for_knight
        elif not self.hinted and all(rebel.shut_in for rebel in remaining):
            self.hinted = True
            self.mission.tell("More rebels are hiding behind locked doors along the streets.")

    def wait_for_knight(self, dt, intent):
        mission = self.mission
        if self.leader.dead:
            self.stage = self.mourn
            return
        near = (self.leader.place - mission.player.body.getPos()).length() < self.talking_distance
        if near and mission.hero.alive and mission.player.grounded and not mission.battle.hero_hunted:
            mission.hero.character.put_everything_away()
            self.begin(self.opening_lines(), [self.arrest, self.release])
            self.stage = self.talk

    def begin(self, lines, choices=()):
        if self.conversation:
            self.conversation.remove()
        self.mission.announce("")
        self.mission.hud.hide()
        self.conversation = Conversation(self.mission.app, self.mission.caption.font, lines, choices)
        self.perform()

    def perform(self):
        line = self.conversation.line
        if line and line.gesture:
            self.leader.character.perform(line.gesture)

    def talk(self, dt, intent):
        spoken = self.conversation.spoken
        choice = self.conversation.advance(dt, intent.actions)
        if self.conversation.spoken != spoken:
            self.perform()
        if choice:
            self.outcome = choice
            self.mission.app.story["fisherwoman"] = "arrested" if choice == self.arrest else "freed"
            self.begin(self.closing_lines())
            self.stage = self.part

    def part(self, dt, intent):
        self.talk(dt, intent)
        if self.conversation.finished:
            self.conversation.hide()
            message, result = self.ending()
            self.stage = self.rest
            self.mission.complete(message, [result])

    def mourn(self, dt, intent):
        self.since_death += dt
        if self.since_death > self.mourning_time and self.mission.hero.alive:
            self.stage = self.rest
            self.mission.fail("The old fisherwoman carried no weapon. Whatever she knew died with her.", ["Take the rebel leader alive."])

    def rest(self, dt, intent):
        return

    def player_intent(self, intent):
        return Intent() if self.holds_player else intent

    def show(self):
        if self.conversation and not self.conversation.finished:
            self.conversation.show()

    def hide(self):
        if self.conversation:
            self.conversation.hide()

    def remove(self):
        if self.conversation:
            self.conversation.remove()
            self.conversation = None
        self.leader.remove()
