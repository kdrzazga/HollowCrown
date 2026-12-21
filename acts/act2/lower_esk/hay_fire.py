from pathlib import Path

from panda3d.core import Filename, Vec3

from game.blaze import Blaze
from game.smoke import SmokeCloud, SmokeRoom
from game.usable import Usable


class HayStack(Usable):
    def __init__(self, centre, use):
        super().__init__("E     set the haystack on fire", centre, use)
        self.centre = centre
        self.radius, self.hand_height = 1.95, 1.1

    def in_reach(self, player, sight):
        aside = Vec3(player.body.getPos() - self.centre)
        aside.z = 0
        if aside.normalize():
            self.place = self.centre + aside * self.radius + Vec3(0, 0, self.hand_height)
        return super().in_reach(player, sight)


class Escape:
    def __init__(self, person, route):
        self.person = person
        self.route = route
        self.arrival, self.running_angle = 0.45, 65.0
        person.turn_pace = 6.0
        person.step_aside()

    def lead(self, danger):
        if self.route and self.person.distance_to(self.route[0]) < self.arrival:
            self.route.pop(0)
        if not self.route:
            self.person.move("idle")
            return danger
        self.person.move("run" if abs(self.person.bearing(self.route[0])) < self.running_angle else "idle")
        return self.route[0]


class HayFire:
    def __init__(self, mission, sentries, clerks):
        self.mission = mission
        self.level, self.hero = mission.level, mission.hero
        self.sentries, self.clerks = sentries, clerks
        self.fire_points = 15
        self.stack = self.level.part("Solid_HayStack")
        self.centre = self.level.marker("HayStack").getPos(self.level.root)
        self.usable = HayStack(self.centre, self.ignite)
        self.archive = SmokeRoom((76.9, 88.2), (13.5, 21.7), None, 20.0)
        self.rooms = [
            SmokeRoom((75.0, 94.0), (22.0, 32.0), 0.0, 15.0, ceiling=5.0),
            SmokeRoom((88.5, 91.7), (13.2, 21.7), 4.0, 14.0),
            SmokeRoom((75.0, 76.6), (4.5, 22.0), 8.0, 17.0),
            SmokeRoom((76.9, 91.7), (4.8, 13.2), 8.0, 22.0),
            SmokeRoom((75.0, 94.0), (-3.0, 4.5), 10.0, 20.0, ceiling=4.0),
            self.archive,
        ]
        self.blaze, self.smoke = None, None
        self.leaving_time = 45.0
        self.escapes = {}
        self.evacuated = False
        self.choking_thickness = 0.3
        self.choking_interval, self.until_choking, self.choking_damage = 3.0, 3.0, 1.0
        self.charring_time, self.charred = 60.0, 0.15
        self.clear_air, self.thick_air = 0.014, 0.13
        self.air_color, self.smoke_color = Vec3(*mission.sky[:3]), Vec3(0.085, 0.085, 0.09)
        self.haze, self.haze_pace = 0.0, 0.8
        self.cough = mission.app.loader.loadSfx(Filename.fromOsSpecific(str(Path(__file__).resolve().parents[3] / "game" / "resources" / "cough.wav")))

    @property
    def burning(self):
        return self.blaze is not None

    def ignite(self):
        first, *others = sorted(self.level.markers("HayFlame"), key=lambda marker: int(marker.getName().split("_")[-1]))
        root = self.level.root
        self.blaze = Blaze(self.level, [first.getPos(root)], [flame.getPos(root) for flame in others])
        self.blaze.break_out()
        self.smoke = SmokeCloud(self.level, self.rooms)
        self.mission.lighting.light_room("HouseLight_Hay", [])
        for name in ("Solid_HayStack", "Decor_LooseHay", "Solid_Ground_Yard", "Solid_YardWalls", "Decor_ChanceryWindows"):
            self.mission.lighting.light(self.level.part(name), self.centre)
        self.mission.experience.earn("Haystack set on fire", self.fire_points)

    def advance(self, dt, eyes):
        if not self.burning:
            return
        self.blaze.advance(dt, eyes)
        if any(door.opened for door in self.mission.street.doors):
            self.archive.open_at(self.smoke.age)
        self.smoke.advance(dt, eyes)
        self.char_stack()
        if self.smoke.age > self.leaving_time and not self.evacuated:
            self.evacuate()
        self.cloud_air(dt)
        if self.hero.alive and not self.mission.plot.holds_player:
            self.blaze.burn(dt, [self.hero])
            self.choke(dt)

    def char_stack(self):
        left = 1 - (1 - self.charred) * min(1.0, self.smoke.age / self.charring_time)
        self.stack.setColorScale(left, left, left, 1)

    def cloud_air(self, dt):
        self.haze += (self.smoke.thickness_at(self.hero.place) - self.haze) * min(1.0, self.haze_pace * dt)
        self.mission.fog.setExpDensity(self.clear_air + (self.thick_air - self.clear_air) * self.haze)
        self.mission.fog.setColor(*(self.air_color + (self.smoke_color - self.air_color) * self.haze))

    def choke(self, dt):
        if self.smoke.thickness_at(self.hero.place) < self.choking_thickness:
            self.until_choking = self.choking_interval
            return
        self.until_choking -= dt
        if self.until_choking <= 0:
            self.until_choking = self.choking_interval
            self.cough.play()
            self.hero.lose_health(self.choking_damage, self.blaze.flames[0])

    def evacuate(self):
        self.evacuated = True
        self.mission.tell("Clerk: Fire! Everybody out!", 6.0)
        refuges = sorted(self.level.markers("Refuge"), key=lambda marker: marker.getName())
        for sentry, refuge in zip(self.sentries, refuges):
            sentry.hurry_to(refuge)
        pathways = self.mission.battle.pathways[True]
        for clerk, refuge in zip(self.clerks, refuges[len(self.sentries):]):
            place = refuge.getPos(self.level.root)
            self.escapes[clerk] = Escape(clerk, [*pathways.route(clerk.place, place), place])

    def lead(self, person):
        escape = self.escapes.get(person)
        return escape.lead(self.centre) if escape else None

    def remove(self):
        self.cough.stop()
        if self.burning:
            self.blaze.remove()
            self.smoke.remove()
