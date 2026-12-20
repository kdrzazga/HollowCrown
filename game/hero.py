from panda3d.core import Vec3

from game.combatant import Blow, Combatant


class Hero(Combatant):
    def __init__(self, avatar):
        blows = {
            "cut": Blow(25, 1.75, 65),
            "thrust": Blow(25, 1.95, 25),
            "feint": Blow(25, 2.05, 25, tricky=True),
            "riposte": Blow(25, 2.05, 35, tricky=True),
            "lunge": Blow(45, 2.35, 25, heavy=True),
        }
        super().__init__(avatar.character, 100.0, blows)
        self.player = avatar.player
        self.light_attacks = "cut", "thrust"
        self.next_light = 0
        self.combo_time, self.since_attack = 1.6, 0.0
        self.other_attacks = "lunge", "feint", "riposte"
        self.weapons = {"weapon 1": self.character.toggle_sword}
        self.lowest_fighting_height = 1.65
        self.guard_frame = 11
        self.fighting_pace = 0.3
        self.announced = None

    @property
    def place(self):
        return self.player.body.getPos()

    @property
    def facing(self):
        return self.player.heading

    @property
    def threatening(self):
        return self.weapon_ready

    @property
    def may_fight(self):
        return self.exposed and self.player.height > self.lowest_fighting_height

    @property
    def weapon_ready(self):
        return self.character.armed or self.character.action == "draw"

    def obey(self, dt, intent):
        self.since_attack += dt
        if self.may_fight:
            for action in intent.actions:
                self.start(action, intent)
            if intent.guarding and self.weapon_ready and not self.character.action:
                self.character.perform("block")
        self.hold_guard(intent)
        self.player.pace = self.pace()

    def start(self, action, intent):
        if action in self.weapons:
            self.weapons[action]()
        elif action == "dodge":
            self.dodge(intent)
        elif action == "jump":
            self.jump()
        elif action == "strike" and self.weapon_ready:
            self.strike_lightly()
        elif action in self.other_attacks and self.weapon_ready:
            self.character.perform(action)

    def jump(self):
        if not self.character.action:
            self.player.jump()

    def strike_lightly(self):
        if self.since_attack > self.combo_time:
            self.next_light = 0
        self.character.perform(self.light_attacks[self.next_light])
        self.next_light = (self.next_light + 1) % len(self.light_attacks)
        self.since_attack = 0.0

    def dodge(self, intent):
        if not self.character.action and self.player.grounded:
            self.character.start_action({1: "dodge_right", -1: "dodge_left"}.get(intent.aside, "dodge_back"))

    def hold_guard(self, intent):
        if self.character.action != "block":
            return
        control = self.character.control("block")
        holding = intent.guarding and not self.character.queued_move and control.getFrame() >= self.guard_frame
        control.setPlayRate(0.0 if holding else self.character.general_speed)

    def pace(self):
        action = self.character.action
        if not action:
            return 1.0
        return 0.0 if action.startswith("dodge") else self.fighting_pace

    def carry_player(self, dt):
        if not self.character.action:
            return
        travel = self.character.step + Vec3(0, self.character.ground_speed * dt, 0)
        self.player.carry = self.actor.getQuat().xform(travel)

    def take_new_attack(self):
        action = self.character.action if self.character.action in self.blows else None
        fresh = action is not None and action != self.announced
        self.announced = action
        return fresh

    def receive(self, blow, attacker):
        windows = self.character.open_windows
        if "evade" in windows:
            return
        guarded = self.guards_against(attacker)
        if "parry" in windows and guarded:
            attacker.stagger()
            return
        damage = blow.damage
        if "block" in windows and guarded:
            damage *= self.blocked_share
            attacker.rest_for(0.7)
        self.lose_health(damage, attacker)

    def advance(self, dt):
        self.recoil.advance(dt)
        self.actor.setP(self.recoil.lean)
