# Hollow Crown: combat rules

Design draft. All numbers are starting values for playtesting.

## Principles

1. **Fights are short and dangerous.** One guard is manageable, three are a problem, five mean you made a mistake.
2. **Every tool has a non-combat use.** A fire bolt lights a room; a rope bolt makes a route.
3. **Non-lethal is a full path, not a handicap.** It costs time and position instead of damage.
4. **The player can read everything.** Enemies telegraph, armour is visible, and sounds have a source.

## Resources

| Resource | Maximum | Recovery |
|---|---|---|
| Health | 100 | Bandages and food only |
| Stamina | 100 | 25 per second, after 1 second without spending |
| Ley charge | 100 | Ley vials; passive recovery up to 20 |

At zero stamina Aldren cannot block or use heavy attacks until he is back to 30.

## Damage

```text
damage = weapon base × hit zone × armour factor × awareness factor
```

| Hit zone | Factor |
|---|---|
| Head | 2.0 |
| Torso | 1.0 |
| Limbs | 0.7 |

| Armour | Cut | Pierce | Blunt | Fire |
|---|---|---|---|---|
| Cloth | 1.0 | 1.0 | 1.0 | 1.3 |
| Leather | 0.8 | 0.9 | 0.9 | 1.0 |
| Mail | 0.5 | 0.8 | 0.9 | 1.0 |
| Plate | 0.2 | 0.5 | 0.8 | 0.7 |

Armour covers zones separately. A mailed guard without a helmet has an unarmoured head.

| Target state | Factor |
|---|---|
| Fighting | 1.0 |
| Searching | 1.5 |
| Unaware | 3.0 |

## Melee

| Action | Stamina | Effect |
|---|---|---|
| Light attack | 12 | Fast; can be chained three times |
| Heavy attack | 28 | Charged; breaks a block |
| Block | 10 per hit | Stops 80% of frontal damage |
| Parry | 8 | Block within 0.2 s of impact; staggers the attacker for 1.2 s |
| Dodge | 18 | Short sidestep |
| Shove | 15 | Pushes; can knock enemies off ledges or into hazards |

### Longsword moves

Times come from the finished animations, at 30 frames per second, for a character with `general_speed` 1.

| Move | Action | Length | Active window | Use |
|---|---|---|---|---|
| Thrust | Light attack | 0.73 s | Hits 0.27–0.40 s | Fastest attack; pierce damage |
| Cut | Light attack | 1.03 s | Hits 0.33–0.47 s | 120° diagonal arc from high right to low left; cut damage |
| Lunge | Heavy attack | 1.13 s | Hits 0.37–0.60 s | Longest reach; slow to recover |
| Feint | Light attack | 1.07 s | Baits 0.13–0.30 s, hits 0.53–0.67 s | High threat, then a low thrust under the block |
| Block | Block | 0.90 s | Blocks 0.17–0.57 s | Two hands on the blade, stops the blow |
| Riposte | Parry | 0.97 s | Parries 0.07–0.27 s, hits 0.43–0.57 s | Turns the blade aside, then thrusts |
| Dodge | Dodge | 0.63 s | Evades 0.10–0.40 s | 0.70 m left or right, 0.75 m back |

### Club moves

Used by the Unbound rebels, who have no training: no feint, no riposte and no lunge. Times are for `general_speed` 1.

| Move | Action | Length | Active window | Use |
|---|---|---|---|---|
| Swing | Light attack | 1.33 s | Hits 0.43–0.57 s | Wide, nearly level blow from right to left; easy to see coming |
| Smash | Heavy attack | 1.43 s | Hits 0.50–0.63 s | Overhead blow; leaves him bent over afterwards |
| Jab | Light attack | 0.87 s | Hits 0.33–0.47 s | Quick poke with the end of the club |
| Block | Block | 1.03 s | Blocks 0.20–0.63 s | Club held level in both hands |
| Dodge | Dodge | 0.63 s | Evades 0.10–0.40 s | As with the longsword |

### Knife moves

Used by Caelan. Times are for `general_speed` 1.

| Move | Action | Length | Active window | Use |
|---|---|---|---|---|
| Slash | Light attack | 0.70 s | Hits 0.20–0.33 s | Fastest cut in the game; short reach |
| Stab | Light attack | 0.63 s | Hits 0.20–0.33 s | Rising thrust with a short step |
| Flurry | Heavy attack | 1.37 s | Hits 0.20–0.33, 0.40–0.57 and 0.80–0.93 s | Slash, backhand, stab |
| Throw | Ranged attack | 1.27 s | Leaves his hand at 0.67 s | Throwing knife from the bandolier, with the left hand |
| Disarm | Parry | 1.03 s | Parries 0.07–0.27 s, disarms 0.43–0.63 s | Turns the blade aside, then shoves with the open left hand |
| Refuse | None | 2.13 s | Open 0.33–1.67 s | Lowers the dagger and raises an open hand; the moment to stop fighting him |
| Dodge | Dodge | 0.63 s | Evades 0.10–0.40 s | As with the longsword |

### Crossbow moves

Used by Ser Mara Venn, who also has every longsword move. Times are for `general_speed` 1.

| Move | Action | Length | Active window | Use |
|---|---|---|---|---|
| Take | Change weapon | 1.47 s | In her hand at 0.47 s | Takes the crossbow from her back |
| Shoot | Ranged attack | 1.27 s | Bolt leaves at 0.57 s | Aims and shoots from the shoulder |
| Reload | Reload | 2.50 s | Open 0.00–1.87 s | Draws the string, takes a bolt from the case, loads it; the moment to attack her |
| Stow | Change weapon | 1.47 s | On her back at 1.00 s | Puts the crossbow back |
| Call out | None | 1.93 s | Calls 0.33–1.47 s | Points with the left hand and gives your position to her allies; sword in hand |

She holds one weapon at a time. Changing from sword to crossbow takes 3.07 s, so closing the distance is a good answer to her.

### Rapier

Used by the Duke of Corvain. He has every longsword move, with about 7 cm more reach, and one more. Times are for `general_speed` 1.

| Move | Action | Length | Active window | Use |
|---|---|---|---|---|
| Salute | None | 2.07 s | Open 0.33–1.67 s | Raises the blade before his face, bows and sweeps it aside; he is open to attack |

### Shield moves

Used by the Crown soldier. He has every longsword move, with the shield held in front. Times are for `general_speed` 1.

| Move | Action | Length | Active window | Use |
|---|---|---|---|---|
| Block | Block | 1.13 s | Blocks 0.13–0.83 s | With the shield; open almost twice as long as a sword block |
| Shield bash | Shove | 1.13 s | Shoves 0.37–0.53 s | Steps in and pushes with the shield |

### Graft moves

Used by the Lantern Wardens. A Warden has every longsword move and the one graft move that belongs to his graft. Times are for `general_speed` 1.

| Move | Action | Length | Active window | Use |
|---|---|---|---|---|
| Ironhand | Shove | 1.43 s | Shoves 0.57–0.77 s | Steps in and punches with the left fist |
| Wardweave | Block | 1.87 s | Wards 0.27–1.50 s | Raises a net of light on the left palm that turns arrows aside |
| Stormstride | Heavy attack | 1.53 s | Dashes 0.37–0.77 s, hits 0.80–1.00 s | Runs 2.40 m and ends in a thrust |

### Iron arm moves

Used by Ser Gunnar Hollis. Times are for `general_speed` 1.

| Move | Action | Length | Active window | Use |
|---|---|---|---|---|
| Slam | Heavy attack | 3.13 s | Hits 0.70–0.80 s, weak point 1.10–2.17 s | Overhead blow into the ground; then the arm is stuck and its shutters open |
| Sweep | Light attack | 1.53 s | Hits 0.50–0.73 s | Wide level blow from right to left; no weak point afterwards |
| Break through | Heavy attack | 1.87 s | Breaks 0.90–1.13 s | Charges 1.50 m and punches through a door or cover |
| Block | Block | 1.27 s | Blocks 0.23–0.80 s | The forearm covers his head |
| Overload | Defeat | 3.00 s | Defeated from 1.87 s | Non-lethal defeat: he clutches the arm and drops to one knee |

He has no dodge.

### Falls

Every fighter can be knocked down or killed. He falls away from the blow: backwards when hit from the front, forwards when hit from behind. The guard dog always falls on its side. These are a *(proposal)*.

| Motion | What happens | Time |
|---|---|---|
| Knockdown | Falls, lies winded, gets up into his guard and keeps his weapon | On the ground after 0.6–0.7 s, up again after 2.1–2.8 s at general speed 1 |
| Death | The weapon drops from his hand, he falls and stays down | Still after 1.1–1.4 s |

- Everyone falls at the same speed, because gravity ignores general speed. Only getting up is slower for slow characters.
- A falling character cannot attack, block, dodge or walk, and cannot be knocked down again before he stands up.
- Someone killed on the ground dies where he lies.

### General speed

Every character has a `general_speed`. It scales everything he does: walking, running, drawing, fighting and dodging. Divide a time in the table by it to get his own time. Active windows stretch too, so a slow enemy is easier to read and parry. Dodge distance does not change with it.

| Character | `general_speed` | Walk | Run | Thrust lands after | Cut lands after |
|---|---|---|---|---|---|
| Ser Aldren Vey | 1.00 | 1.2 m/s | 3.2 m/s | 0.27 s | 0.33 s |
| Dock guard | 0.65 | 0.7 m/s | 1.9 m/s | 0.41 s | 0.51 s |

The Unbound rebel has 0.8: he walks at 0.9 m/s and runs at 2.5 m/s. His jab lands after 0.42 s, his swing after 0.54 s and his smash after 0.63 s.

The Fisherwoman has 0.7: she walks at 0.5 m/s and hurries at 1.0 m/s. She has no fight moves.

Caelan has 1.15: he walks at 1.4 m/s and runs at 3.7 m/s. His slash and stab land after 0.17 s.

Mara has 0.95: she walks at 1.2 m/s and runs at 3.2 m/s, because her longer legs make up for it. Her thrust lands after 0.28 s and her cut after 0.35 s. A reload takes her 2.6 s.

Gunnar has 0.45: he walks at 0.4 m/s and runs at 1.1 m/s. His slam lands after 1.56 s and his weak point then stays open for 2.4 s. His sweep lands after 1.11 s. At his size the charge covers 1.73 m.

Ilsen has 0.7: he walks at 0.3 m/s and hurries at 0.8 m/s. He has no fight moves.

Tessaly has 1.05: she walks at 1.1 m/s and runs at 3.1 m/s. Oduvar has 0.75: he walks at 0.6 m/s and hurries at 1.4 m/s. Neither has fight moves.

The Crown soldier has 0.8: he walks at 0.9 m/s and runs at 2.5 m/s. His thrust lands after 0.33 s, his cut after 0.42 s and his shield bash after 0.46 s.

The Lantern Warden has 0.9: he walks at 1.1 m/s and runs at 3.0 m/s. His thrust lands after 0.30 s, his cut after 0.37 s and an Ironhand punch after 0.63 s. At his size Stormstride covers 2.50 m.

The Duke of Corvain has 0.9: he walks at 1.1 m/s and runs at 2.9 m/s. His thrust lands after 0.30 s and his cut after 0.37 s.

A staggered enemy can be struck for double damage or subdued without killing.

## Weapons

| Weapon | Base damage | Type | Noise | Role |
|---|---|---|---|---|
| Longsword, light | 25 | Cut | 12 m | Reliable open combat |
| Longsword, heavy | 45 | Cut | 14 m | Breaks blocks |
| Longsword, pommel | 18 | Blunt | 8 m | Non-lethal; effective against plate |
| Club (rebels) | 20 | Blunt | 10 m | Slow and easy to read; hurts through mail |
| Dagger | 15 | Pierce | 3 m | Silent takedown from behind |
| Throwing knife | 22 | Pierce | 4 m | Quick ranged hit; retrievable |
| Crossbow | 55 | Pierce | 10 m | Slow reload (2.5 s) |
| Alchemical bomb | 70, falling to 0 at 4 m | Fire | 40 m | Groups, doors, distraction |
| Ley-staff (Act III) | 40 | Ignores armour | 20 m | Uses 15 ley charge per strike |

### Crossbow bolts

| Bolt | In combat | Elsewhere |
|---|---|---|
| Broadhead | Standard damage | Cuts ropes, breaks lamps |
| Sleep | No damage. Unaware targets drop in 2 s, alerted ones in 8 s | Guard dogs, witnesses |
| Fire | 25 damage, then 5 per second for 5 s | Lights torches, burns webs and oil |
| Rope | Entangles for 4 s | Creates a climbing route on wood |

### Carry limits

One longsword, one dagger, one crossbow, 12 bolts in total, 6 throwing knives and 3 bombs. The ley-staff replaces the longsword slot.

## Stealth

- **Visibility** combines light, stance, movement and distance. Designers place light zones by hand.
- **Alert states:** calm → suspicious → searching → fighting. Losing sight of Aldren steps back down to searching, then suspicious. Guards who found a body never return to calm.
- **Takedowns** work only on calm or suspicious enemies from behind: dagger (lethal, 1 s) or choke (non-lethal, 3 s).
- **Bodies** can be carried, hidden and found.
- **Disguises** work at a distance. Officers see through them at close range.

## Grafts in combat

| Graft | Cost | Effect |
|---|---|---|
| Soulsight | 5 per second | See living beings through walls within 15 m |
| Truthsight | None | No combat effect; reveals bluffing enemies who are ready to surrender |
| Ironhand | 20 | Break a door or throw a body for 40 blunt damage |
| Wardweave | 10 per projectile | Deflects frontal arrows while blocking |
| Stormstride | 8 per second | Silent sprint |
| Featherfall | None | No fall damage; enables drop takedowns |
| Shadowskin | 10 per second | Invisible in dark zones; ends on attack |
| Ashward | None | 75% resistance to the Greying |
| Echo | None | Hear nearby intentions: warns 0.5 s before an unseen attack |
| Dominion | 40 | Control one ordinary enemy for 8 s; Wardens are immune |

## Enemies

| Enemy | Health | Armour | Behaviour |
|---|---|---|---|
| Unbound rebel | 45 | Cloth | Flees below 30% health |
| Guard dog | 50 | None | Bites for 14, mauls for 20, pounces for 16 *(proposal)* |
| Dock guard | 60 | Leather | Calls for help |
| Crown soldier | 80 | Mail | Blocks, works in pairs |
| Lantern Warden | 120 | Plate | Uses one graft |
| Mara Venn | 260 | Mail | Parries repeated attacks |
| Gunnar Hollis | 400 | Plate | Weak point after each slam |

Check: a dock guard falls to three light torso hits (25 × 0.8 = 20 each). An unaware guard falls to one crossbow bolt. A Warden in plate takes 24 light torso hits, so the player must use blunt attacks, staggers, fire or another route.

## Surrender and non-lethal play

- Ordinary enemies may surrender when alone, disarmed or below 25% health.
- Killing someone who surrendered is recorded as a separate world fact.
- Non-lethal tools: pommel, choke, sleep bolts, rope bolts, shove and persuasion.
- Unconscious enemies stay down unless another enemy wakes them.
- Accidental deaths count. Dropping an unconscious man into water kills him.
- Named enemies always have at least one non-lethal outcome.

## Consequences

The game records who died, who was spared, who saw Aldren and whether an alarm was raised. Missions and dialogue read these facts; combat never changes the story directly.

## First playtest: Saltgate Docks

Longsword, dagger, broadhead and sleep bolts, five rebels, Soulsight and Ironhand. Test three questions:

1. Can a new player beat one enemy and fear three?
2. Is the mission as satisfying without a kill?
3. Does the player understand every death?
