import random

from panda3d.core import Vec3

from game.belt import Belt, BeltItem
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
        self.side = "crown"
        self.guardian = None
        self.invincible = False
        self.concealed = False
        self.width = 0.36
        self.strong_arms, self.wardweave = 0, 0
        self.armour_share = 1.0
        self.deflecting = random.Random(37)
        self.deflecting_share = 0.5
        self.player = avatar.player
        self.light_attacks = "cut", "thrust"
        self.next_light = 0
        self.combo_time, self.since_attack = 1.6, 0.0
        self.other_attacks = "lunge", "feint", "riposte"
        self.belt = Belt()
        self.belt.add(BeltItem("sword", "sword.png", use=lambda: self.wield("sword"), in_use=lambda: self.weapon_ready and self.blade == "sword"))
        self.blade_models = {"sword": self.character.weapon.model}
        self.axe_strength = 1.75
        self.blows |= {f"axe_{name}": Blow(blow.damage * self.axe_strength, blow.reach + 0.15, blow.half_angle, blow.heavy, blow.tricky) for name, blow in blows.items()}
        self.blade = "sword"
        self.next_blade = None
        self.lowest_fighting_height = 1.65
        self.guard_frame = 11
        self.fighting_pace = 0.3
        self.announced = None

    def receive_keys(self, model, ring):
        self.character.receive_keys(model, ring)
        self.belt.add(BeltItem("keys", "keys.png", use=self.character.toggle_keys, in_use=lambda: self.character.keys_in_hand))

    def receive_crossbow(self):
        self.character.receive_crossbow()
        self.belt.add(BeltItem("crossbow", "crossbow.png", use=self.character.toggle_crossbow, in_use=lambda: self.character.crossbow_in_hand))

    def receive_axe(self):
        self.blade_models["axe"] = self.character.load_model("Axe")
        self.belt.add(BeltItem("axe", "axe.png", use=lambda: self.wield("axe"), in_use=lambda: self.weapon_ready and self.blade == "axe"))

    def receive_pickaxe(self):
        self.blade_models["pickaxe"] = self.character.load_model("Pickaxe")
        self.belt.add(BeltItem("pickaxe", "pickaxe.png", use=lambda: self.wield("pickaxe"), in_use=lambda: self.weapon_ready and self.blade == "pickaxe"))

    def surrender_weapons(self):
        self.next_blade = None
        self.character.weapon.model.hide()
        for blade in ("sword", "axe"):
            self.belt.remove(blade)
        if self.belt.carries("crossbow"):
            self.give_away_crossbow()

    def wield(self, blade):
        if self.character.action:
            return
        if blade != self.blade and self.character.armed:
            self.next_blade = blade
        elif blade != self.blade:
            self.change_blade(blade)
        self.character.toggle_sword()

    def swap_blade_when_sheathed(self):
        if self.next_blade and not self.character.armed and not self.character.action:
            self.change_blade(self.next_blade)
            self.next_blade = None
            self.character.toggle_sword()

    def change_blade(self, blade):
        weapon = self.character.weapon
        old_model, new_model = weapon.model, self.blade_models[blade]
        new_model.reparentTo(weapon.holder)
        new_model.setMat(weapon.offset)
        old_model.detachNode()
        weapon.model = new_model
        self.blade = self.character.blade = blade

    def give_away_crossbow(self):
        character = self.character
        character.crossbow.attach(character.crossbow_sockets["crossbow_to_back"])
        character.crossbow_in_hand = False
        character.queued_move = None
        character.crossbow.model.hide()
        self.belt.remove("crossbow")

    @property
    def hurt(self):
        return self.alive and self.health < self.full_health

    def eat(self, healing):
        self.health = min(self.full_health, self.health + healing)

    @property
    def place(self):
        return self.player.body.getPos()

    @property
    def height(self):
        return self.player.height

    @property
    def facing(self):
        return self.player.heading

    @property
    def threatening(self):
        return self.weapon_ready or self.character.crossbow_in_hand

    @property
    def may_fight(self):
        return self.exposed and self.player.height > self.lowest_fighting_height

    @property
    def weapon_ready(self):
        return self.character.armed or self.character.action in ("draw", "axe_draw")

    def obey(self, dt, intent):
        self.since_attack += dt
        if self.may_fight:
            for action in intent.actions:
                self.start(action, intent)
            if intent.guarding and self.weapon_ready and not self.character.action:
                self.character.perform("block")
            if self.character.crossbow_in_hand and not self.character.loaded and not self.character.action:
                self.character.perform("reload")
        self.hold_guard(intent)
        self.player.pace = self.pace()

    def start(self, action, intent):
        if action.startswith("belt"):
            self.belt.use(action)
        elif action == "dodge":
            self.dodge(intent)
        elif action == "jump":
            self.jump()
        elif action == "strike" and self.character.crossbow_in_hand:
            self.shoot()
        elif action == "strike" and self.weapon_ready:
            self.strike_lightly()
        elif action in self.other_attacks and self.weapon_ready:
            self.character.perform(action)

    def shoot(self):
        if self.character.loaded and not self.character.action:
            self.character.perform("shoot")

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
        if self.character.action not in ("block", "axe_block"):
            return
        control = self.character.control(self.character.action)
        holding = intent.guarding and not self.character.queued_move and control.getFrame() >= self.guard_frame
        control.setPlayRate(0.0 if holding else self.character.general_speed)

    def pace(self):
        action = self.character.action
        if not action:
            return 1.0
        return 0.0 if action.removeprefix("axe_").startswith("dodge") else self.fighting_pace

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
        if "evade" in windows or self.deflects(blow):
            return
        guarded = self.guards_against(attacker)
        if "parry" in windows and guarded:
            attacker.stagger()
            return
        damage = blow.damage * self.armour_share
        if "block" in windows and guarded:
            damage *= self.blocked_share
            attacker.rest_for(0.7)
        self.lose_health(damage, attacker)

    def deflects(self, blow):
        return blow.ranged and self.wardweave > 0 and (self.wardweave > 1 or self.deflecting.random() < self.deflecting_share)

    def lose_health(self, damage, attacker):
        if self.invincible or not self.alive:
            return
        if damage >= self.health and self.guardian and self.guardian():
            return
        super().lose_health(damage, attacker)

    def advance(self, dt):
        self.swap_blade_when_sheathed()
        self.recoil.advance(dt)
        self.actor.setP(self.recoil.lean)
