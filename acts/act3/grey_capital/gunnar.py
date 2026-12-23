from panda3d.core import CollisionCapsule, Vec3

from acts.act3.grey_capital.farewell import SickKoobah
from game.bystander import Bystander
from game.combatant import Blow, Combatant
from game.conversation import Line
from game.cut_scene import CutScene, Shot
from game.enemy import Enemy, PostKeeper
from game.plot import Plot


class RoadGunnar(PostKeeper, Enemy):
    def __init__(self, character, marker, level):
        blows = {"slam": Blow(45, 2.05, 35, heavy=True), "sweep": Blow(30, 2.10, 75)}
        super().__init__(character, marker, level, 260.0, blows, CollisionCapsule(0, 0, 0.35, 0, 0, 1.55, 0.30), tall=True)
        self.height, self.width = 2.0, 0.42
        self.near, self.waiting_distance = 1.65, 2.8
        self.alarmed = self.loose = True
        self.unaware_factor = 1.0
        self.visible_distance, self.tracking_distance = 120.0, 45.0
        self.sinking, self.sinking_speed, self.gravity = False, 0.0, 9.8
        self.shaft_middle = None
        self.bottom = -8.95
        self.keep_this_post()

    def receive(self, blow, attacker):
        if self.sinking:
            return
        self.lose_health(blow.damage, attacker)
        if not self.alive:
            self.obstacle.stash()

    def stand_down(self):
        if self.alive and not self.sinking:
            self.walker.body.setPos(self.post)
            self.heading = self.post_heading
            self.route = []
            self.place_actor()

    def drop_into(self, middle):
        self.sinking = True
        self.shaft_middle = middle
        self.character.interrupt()
        self.obstacle.stash()

    def advance(self, dt, rival, battle):
        if not self.sinking:
            super().advance(dt, rival, battle)
            return
        self.character.advance(dt)
        self.recoil.advance(dt)
        body = self.walker.body
        if self.alive:
            self.sinking_speed += self.gravity * dt
            inward = (self.shaft_middle - self.place) * min(1.0, 3.0 * dt)
            height = self.place.z - self.sinking_speed * dt
            body.setPos(self.place.x + inward.x, self.place.y + inward.y, max(self.bottom, height))
            if height <= self.bottom:
                Combatant.crush(self)
        self.place_actor()


class StagedGunnar(Bystander):
    def __init__(self, character, marker, level, lighting):
        super().__init__(character, marker, level, lighting)
        self.handed_over = False

    def leave(self):
        self.present = False
        self.obstacle.stash()

    def remove(self):
        if not self.handed_over:
            super().remove()


class DoomedKoobah(SickKoobah):
    def fall(self):
        if not self.character.dead:
            self.character.gesture = None
            self.character.die()
            self.step_aside()

    def leave(self):
        self.fall()


class RoadMeeting(CutScene):
    def __init__(self, mission, gunnar, gunnar_marker, koobah):
        self.hunter, self.friend, self.knight = "Ser Gunnar Hollis", "Koobah", "Ser Aldren Vey"
        self.gunnar, self.gunnar_marker, self.koobah = gunnar, gunnar_marker, koobah
        self.outside, self.in_view = 65.5, 38.0
        self.waiting = False
        self.until_plea, self.plea_interval = 1.0, 6.0
        self.killing_line = 3
        self.fighter = None
        middle = gunnar.place + Vec3(-1.0, 0, 0)
        both = Shot(middle + Vec3(-3.4, -3.4, 1.8), middle + Vec3(0, 0, 1.3))
        hunter = Shot(gunnar.place + Vec3(-2.9, 1.7, 1.5), gunnar.place + Vec3(0, 0, 1.95))
        friend = Shot(gunnar.place + Vec3(-0.6, 2.2, 1.6), middle + Vec3(-1.0, 0, 1.2))
        actors = {self.hunter: gunnar}
        lines, shots = self.lone_challenge(), [both, hunter, hunter]
        if koobah:
            actors[self.friend] = koobah
            lines, shots = self.killing(), [both, friend, hunter, both, both, hunter, hunter]
        gunnar.character.armed = True
        hero = mission.hero
        super().__init__(mission, lines, shots, actors, lambda: hero.alive and hero.place.x > self.outside)
        self.after = [self.take_the_field]

    def killing(self):
        return [
            Line(self.hunter, "You walked with Vey. I can smell the smoke of Ravenmoor on you.", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            Line(self.friend, "I'm a sick man going home, ser. Look at my hands. There's nothing here to kill.", "beg", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            Line(self.hunter, "Then it is a mercy.", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            Line(self.knight, "Gunnar! No!", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3", duration=4.0),
            Line(self.hunter, "He never said your name. I thought you should know that.", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            Line(self.knight, "He was going home.", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            Line(self.hunter, "So was I, until your heart refused to stop. No rune this time, Vey. Only iron.", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
        ]

    def lone_challenge(self):
        return [
            Line(self.hunter, "One road to Deepvault. I only had to wait.", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            Line(self.knight, "Look behind me, Gunnar. The whole city is dying, and the Order lit the fire.", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            Line(self.hunter, "I was sent for one man. No rune this time, Vey. Only iron.", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
        ]

    def perform(self):
        super().perform()
        if self.koobah and self.conversation.spoken == self.killing_line:
            self.gunnar.character.perform("slam")

    def advance(self, dt, intent):
        if not self.started:
            self.wait_on_the_road(dt)
        super().advance(dt, intent)
        if not self.started or not self.koobah:
            return
        if "hit" in self.gunnar.character.open_windows and not self.finished:
            self.koobah.fall()
        if self.finished and not self.mission.plot.holds_player:
            self.koobah.advance(dt)

    def wait_on_the_road(self, dt):
        hero = self.mission.hero
        if not self.waiting:
            if hero.place.x < self.in_view:
                return
            self.waiting = True
            for actor in self.actors.values():
                actor.appear()
        for actor in self.actors.values():
            actor.advance(dt)
        self.until_plea -= dt
        if self.koobah and self.until_plea < 0:
            self.until_plea = self.plea_interval
            self.koobah.character.perform("beg")

    def sighting(self):
        words = "Aldren: That's Koobah, beyond the bars. And Gunnar is standing over him." if self.koobah else "Aldren: Gunnar. Beyond the bars, in the middle of the road. He is waiting for me."
        return Line(self.knight, words, mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3", duration=7.0)

    def sighted(self):
        hero = self.mission.hero
        in_street = self.waiting and not self.started and 44.0 < hero.place.x < 62.0 and abs(hero.place.y) < 5.0
        return in_street and not self.mission.plot.holds_player and abs(hero.bearing(self.gunnar.place)) < 30.0

    def take_the_field(self):
        mission = self.mission
        self.gunnar.handed_over = True
        self.gunnar.character.interrupt()
        self.gunnar.character.action = None
        self.fighter = RoadGunnar(self.gunnar.character, self.gunnar_marker, mission.level)
        mission.battle.lighting.light(self.fighter.actor, self.fighter.place)
        mission.battle.rebels.append(self.fighter)


class RottenShaft(Plot):
    def __init__(self, mission, meeting):
        self.mission, self.meeting = mission, meeting
        level = mission.level
        self.middle = level.marker("Shaft").getPos(level.root)
        self.half_width, self.foothold = 1.6, 0.35
        self.creak_time, self.creaking = 0.25, 0.0
        self.deadly_depth = -6.0
        self.broken = False
        self.points = 30
        self.noticing_distance, self.noticing_angle = 14.0, 35.0

    def remark(self):
        return Line("Ser Aldren Vey", "Aldren: These bars look damaged. I guess they would not fall under my weight.", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3", duration=7.0)

    def noticed(self):
        hero = self.mission.hero
        if self.broken or not self.meeting.finished or self.mission.plot.holds_player:
            return False
        near = hero.distance_to(self.middle) < self.noticing_distance
        return near and abs(hero.bearing(self.middle)) < self.noticing_angle and self.mission.battle.sight.sees(hero.place, self.middle)

    def covers(self, place, margin):
        offset = place - self.middle
        return max(abs(offset.x), abs(offset.y)) < self.half_width - margin

    def advance(self, dt, intent):
        gunnar, hero = self.meeting.fighter, self.mission.hero
        if not self.broken and gunnar and gunnar.alive and self.covers(gunnar.place, self.foothold):
            self.creaking += dt
            if self.creaking > self.creak_time:
                self.give_way(gunnar)
        if self.broken and hero.alive and hero.place.z < self.deadly_depth:
            self.swallow(hero)

    def give_way(self, gunnar):
        self.broken = True
        level = self.mission.level
        level.part("Solid_ShaftBoards").hide()
        for solid in level.solids_of("Solid_ShaftBoards"):
            solid.stash()
        level.part("Decor_BrokenBoards").show()
        gunnar.drop_into(self.middle)
        self.mission.experience.earn("Gunnar lured onto the rotten boards", self.points)
        self.mission.tell("The boards break under Gunnar, and the old mine takes him.", 6.0)

    def swallow(self, hero):
        hero.lose_health(hero.health, self.meeting.fighter)
        if hero.alive and not self.mission.shelter.rescue_pending:
            self.mission.player.place(self.mission.level.marker("ShaftEdge"))
            self.mission.avatar.place()
