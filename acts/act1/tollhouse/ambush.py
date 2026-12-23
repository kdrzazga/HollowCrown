from game.conversation import Line
from game.talk import TalkPlot


class Ambush(TalkPlot):
    def __init__(self, mission, meeting, door, house):
        super().__init__(mission, meeting.koobah)
        self.meeting, self.koobah = meeting, meeting.koobah
        self.door, self.house = door, house
        self.knight, self.informant = "Ser Aldren Vey", "Koobah"
        self.disarming = False
        self.hiding_place = mission.level.marker("Koobah")
        self.threshold = mission.place_of("LastRoomEntry")
        self.escape = mission.places_along("Escape")
        self.arrival = 0.4
        self.cowering_time, self.since_shout = 2.6, 0.0
        self.lost_distance = 12.0
        self.fleeing_turn_pace = 10.0
        self.stage = self.wait_for_parting

    @property
    def guards(self):
        return self.mission.battle.house_guards[self.house]

    @property
    def ready_to_talk(self):
        place = self.mission.player.body.getPos()
        return place.x > self.threshold.x and self.mission.hero.alive and self.mission.player.grounded

    def wait_for_parting(self, dt, intent):
        if self.meeting.parted:
            self.koobah.stand_at(self.hiding_place)
            self.koobah.appear()
            self.stage = self.wait_for_knight

    def wait_for_knight(self, dt, intent):
        self.koobah.advance(dt)
        if self.ready_to_talk:
            self.begin([
                Line(self.knight, "It's you! You are with the rebels!", mp3='acts/act1/tollhouse/resources/ambush-k1.mp3'),
                Line(self.informant, "You will die! Guards!", "give_directions", mp3='acts/act1/tollhouse/resources/kub1.mp3'),
            ])
            self.stage = self.talk

    def talk(self, dt, intent):
        self.koobah.advance(dt, self.mission.player.body.getPos())
        self.converse(dt, intent)
        if self.conversation.finished:
            self.end_talk()
            self.let_guards_in()
            self.stage = self.cower

    def let_guards_in(self):
        self.door.open()
        self.mission.battle.open_house(self.house)
        self.mission.tell(f"{self.knight}: A dock guard? You serve the Crown!")
        self.koobah.step_aside()
        self.koobah.character.perform("cower")

    def cower(self, dt, intent):
        self.since_shout += dt
        self.koobah.advance(dt)
        if self.since_shout > self.cowering_time:
            self.koobah.turn_pace = self.fleeing_turn_pace
            self.stage = self.flee

    def flee(self, dt, intent):
        self.koobah.move("run")
        self.koobah.advance(dt, self.escape[0])
        if self.koobah.distance_to(self.escape[0]) < self.arrival:
            self.escape.pop(0)
        if not self.escape or self.lost_from_sight():
            self.koobah.leave()
            self.stage = self.wait_for_victory

    def lost_from_sight(self):
        place = self.mission.player.body.getPos()
        return self.koobah.distance_to(place) > self.lost_distance and not self.mission.battle.sight.sees(place, self.koobah.place)

    def wait_for_victory(self, dt, intent):
        if not any(guard.alive for guard in self.guards):
            self.mission.tell("The informant got away. The keys on the wall may open the Tollhouse.")
            self.stage = self.rest
