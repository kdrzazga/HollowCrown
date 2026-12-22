from pathlib import Path

from panda3d.core import Filename

from game.belt import BeltItem


class Masquerade:
    def __init__(self, mission):
        self.mission = mission
        self.masked = False
        self.alarm_raised = False
        self.on_alarm = []
        self.wall, self.palace_west = -24.0, -7.5
        self.garden_north, self.palace_south = -4.0, -0.5
        self.garden_south, self.palace_east, self.yard_south = -28.0, 48.5, 12.0
        self.park_east, self.park_north = 54.0, 33.0
        self.terrace = (12.0, 23.0), (-5.5, -0.5)
        self.whole_palace = 1000.0
        path = Path(__file__).resolve().parents[3] / "game" / "resources" / "bell.wav"
        self.bell = mission.app.loader.loadSfx(Filename.fromOsSpecific(str(path)))

    def receive_mask(self):
        self.mission.hero.belt.add(BeltItem("mask", "mask.png", use=self.switch_mask, in_use=lambda: self.masked))
        self.switch_mask()

    def switch_mask(self):
        self.masked = not self.masked
        self.mission.hero.character.wear_mask(self.masked)

    def on_terrace(self, place):
        (west, east), (south, north) = self.terrace
        return west < place.x < east and south < place.y < north

    def in_garden(self, place):
        if not self.on_the_grounds(place) or self.on_terrace(place):
            return False
        if place.x < self.palace_west:
            return place.y < self.garden_north
        return place.y < self.palace_south or (place.x > self.palace_east and place.y < self.yard_south)

    def on_the_grounds(self, place):
        return self.wall < place.x < self.park_east and self.garden_south < place.y < self.park_north

    def gives_himself_away(self, stranger):
        if stranger is not self.mission.hero:
            return self.alarm_raised
        return self.on_the_grounds(stranger.place) and (not self.masked or stranger.threatening)

    def advance(self):
        if self.alarm_raised:
            return
        if self.mission.bombs.explosions:
            self.raise_alarm("The whole palace heard that. The ball is over.")
        elif any(guard.alive and guard.alarmed for guard in self.mission.palace_guards):
            self.raise_alarm("Guard: That is no guest! Sound the bell!")

    def raise_alarm(self, words):
        if self.alarm_raised:
            return
        self.alarm_raised = True
        self.bell.play()
        self.mission.tell(words, 6.0)
        for guard in (*self.mission.palace_guards, *self.mission.garden_guards):
            guard.alarmed = True
            guard.tracking_distance = self.whole_palace
        for consequence in self.on_alarm:
            consequence()

    def remove(self):
        self.bell.stop()
