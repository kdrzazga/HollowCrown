import math
import random

from panda3d.core import Vec3

from game.explosion import Effect


class Ground:
    def __init__(self, place):
        self.place = place


class GraftPowers:
    def __init__(self, mission):
        self.mission = mission
        self.sheet = mission.app.sheet
        self.chance = random.Random(29)
        self.aim_angle = 7.0
        self.soulsight_ranges = (0.0, 20.0, 40.0)
        self.soulsight_on = False
        self.mark_size = 0.55
        self.calm_mark, self.alarmed_mark = (1.0, 0.75, 0.30, 0.9), (1.0, 0.25, 0.20, 0.9)
        self.marks = Effect(mission.level, (0, 0, 0), "soulsight", 3)
        self.mark_cards = []
        self.dominion_ranges = (0.0, 12.0, 20.0)
        self.dominion_times = (0.0, 12.0, 24.0)
        self.dominion_rest = 40.0
        self.since_dominion = self.dominion_rest
        self.dominated = {}
        self.dominated_tint = (0.60, 0.78, 1.35, 1)
        self.echo_ranges = (0.0, 15.0, 30.0)
        self.lantern_reach = 7.0
        self.safe_fall, self.fall_damage_per_metre = 3.0, 12.0
        self.stride_shares = (1.0, 1.2, 1.4)
        self.feather_jumps = (0.0, 0.0, 0.35)
        self.thoughts = {
            "calm": (
                "Cold night. My sister needs Mercy more than the Duke does.",
                "If the Wardens come, I run. Nobody pays me to die.",
                "One more crate of Mercy and the infirmary lasts a week.",
                "I keep hearing boots. It's only the wind. It's only the wind.",
            ),
            "alarmed": (
                "A Warden! Keep the club up, keep it up...",
                "He's fast. Too fast. They put iron in him.",
                "Surround him. Nobody fights three at once.",
                "Run? No. They'd hang my family.",
            ),
            "dog": ("Meat. Fear. Meat.", "Stranger. Bite the stranger.", "Master is angry. Angry is good."),
            "ally": ("Stay behind the knight and you live to see morning.", "So that's what a full Crown Graft looks like.", "Orders are orders."),
        }
        self.natural_speed, self.natural_jump = mission.player.run_speed, mission.player.jump_height
        self.apply_passive_powers()

    def rank(self, option_name):
        return self.sheet.graft_rank(option_name)

    def apply_passive_powers(self):
        player, hero = self.mission.player, self.mission.hero
        player.run_speed = self.natural_speed * self.stride_shares[self.rank("Stormstride")]
        player.jump_height = self.natural_jump + self.feather_jumps[self.rank("Featherfall")]
        hero.strong_arms = self.rank("Ironhand")
        hero.wardweave = self.rank("Wardweave")
        if self.rank("Ironhand") > 1:
            for blow in hero.blows.values():
                blow.tricky = True

    def advance(self, dt):
        self.since_dominion += dt
        self.conceal_hero()
        self.check_landing()
        self.show_marks()
        self.release_minds(dt)

    def conceal_hero(self):
        rank = self.rank("Shadowskin")
        player, hero = self.mission.player, self.mission.hero
        quiet = player.crouched or (rank > 1 and self.mission.avatar.speed < self.mission.avatar.running_speed)
        hero.concealed = rank > 0 and quiet and self.in_darkness(hero.place)

    def in_darkness(self, place):
        return all((lantern.getPos(self.mission.level.root) - place).length() > self.lantern_reach for lantern in self.mission.lighting.lanterns)

    def check_landing(self):
        player = self.mission.player
        speed, player.landing_speed = player.landing_speed, 0.0
        height = speed * speed / (2 * player.gravity)
        if height > self.safe_fall and not self.rank("Featherfall"):
            hero = self.mission.hero
            hero.lose_health((height - self.safe_fall) * self.fall_damage_per_metre, Ground(hero.place + Vec3(0, 0.5, 0)))

    def switch_soulsight(self):
        if self.rank("Soulsight"):
            self.soulsight_on = not self.soulsight_on
            self.mission.tell(f"Soulsight {'open' if self.soulsight_on else 'closed'}", 2.0)

    def show_marks(self):
        reach = self.soulsight_ranges[self.rank("Soulsight")]
        eyes = self.mission.player.eyes
        seen = [enemy for enemy in self.living_enemies() if (enemy.place - eyes).length() < reach] if self.soulsight_on else []
        while len(self.mark_cards) < len(seen):
            card = self.marks.floating("mark", True)
            card.setDepthTest(False)
            card.setBin("fixed", 60)
            card.setScale(self.mark_size)
            self.mark_cards.append(card)
        for card, enemy in zip(self.mark_cards, seen):
            card.setPos(enemy.place + Vec3(0, 0, enemy.height * 0.6))
            card.setColorScale(*(self.alarmed_mark if enemy.alarmed else self.calm_mark))
            card.show()
        for card in self.mark_cards[len(seen):]:
            card.hide()

    def living_enemies(self):
        return [enemy for enemy in self.mission.battle.enemies if enemy.alive and not enemy.dominated]

    def looked_at(self, reach, candidates, through_walls=False):
        mission = self.mission
        eyes = mission.player.eyes
        ahead = mission.level.root.getRelativeVector(mission.app.camera, Vec3(0, 1, 0))
        ahead.normalize()
        nearest, smallest = None, self.aim_angle
        for candidate in candidates:
            target = candidate.place + Vec3(0, 0, candidate.height * 0.6)
            offset = target - eyes
            distance = offset.length()
            if distance > reach or distance < 0.1:
                continue
            angle = math.degrees(math.acos(max(-1.0, min(1.0, offset.dot(ahead) / distance))))
            if angle < smallest and (through_walls or mission.battle.sight.clear(eyes, target)):
                nearest, smallest = candidate, angle
        return nearest

    def thought(self):
        rank = self.rank("Echo")
        if not rank or self.mission.plot.holds_player:
            return ""
        battle = self.mission.battle
        people = [person for person in (*battle.enemies, *battle.allies) if person.alive]
        person = self.looked_at(self.echo_ranges[rank], people, through_walls=rank > 1)
        if not person:
            return ""
        kind = "ally" if person in battle.allies or person.dominated else "dog" if person.height < 1.2 else "alarmed" if person.alarmed else "calm"
        pool = self.thoughts[kind]
        return f"Echo:     \"{pool[id(person) // 16 % len(pool)]}\""

    def take_mind(self):
        rank = self.rank("Dominion")
        if not rank or not self.mission.running or self.mission.plot.holds_player:
            return
        if self.since_dominion < self.dominion_rest:
            self.mission.tell(f"Dominion rests for {math.ceil(self.dominion_rest - self.since_dominion)} s", 2.0)
            return
        minds = [enemy for enemy in self.living_enemies() if not enemy.shut_in]
        enemy = self.looked_at(self.dominion_ranges[rank], minds)
        if not enemy:
            self.mission.tell("No mind within reach", 2.0)
            return
        self.since_dominion = 0.0
        self.dominated[enemy] = (self.dominion_times[rank], enemy.side)
        enemy.dominated = True
        enemy.side = "crown"
        enemy.alarmed = enemy.loose = True
        self.mission.battle.choices[enemy] = None
        enemy.actor.setColorScale(*self.dominated_tint)
        self.mission.tell("Dominion: the mind is yours for a while", 3.0)

    def release_minds(self, dt):
        for enemy, (left, side) in list(self.dominated.items()):
            left -= dt
            if left > 0 and enemy.alive:
                self.dominated[enemy] = (left, side)
                continue
            del self.dominated[enemy]
            enemy.dominated = False
            enemy.side = side
            self.mission.battle.choices[enemy] = None
            enemy.actor.clearColorScale()

    def remove(self):
        self.marks.remove()
