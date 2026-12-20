# Saltgate Docks

The first mission of Act I, as a grey-box: simple shapes to settle scale, routes and speed. Nine rebels stand in the east corridor and four guard dogs wait behind the bars at its end. Two more guard the street north of the warehouse yard: one in the middle of it and one behind the corner of the yard wall. The rebels ignore Aldren until he draws his sword in their sight or hits one of them.

## Ways into the warehouse

| Route | Where |
|---|---|
| Front gate | Through the walled yard, on the west side |
| Water | Stairs at the quay edge, along the jetty, then crouch under the low gate |
| Bunkroom | Further along the jetty, up the steps by the lantern, then crouch through the low entrance |
| Side door | Around the yard by the street, in the north alley |

Inside, stairs lead to a loft with the fisherwoman's room. A door in the east wall opens on a corridor that ends at the dog cage. The storeroom is on its north side and the bunkroom on its south side. A lever on the bunkroom's north wall raises the bars. The dogs then attack whoever is nearest, rebels and Aldren alike. Falling into the harbour puts the player back on the last firm ground.

## The crate trap

Crates hang on a platform just inside the front gate. Their rope runs over a pulley under the roof, over a second pulley above the loft, and down to a cabinet there. The lever beside the cabinet drops them. They kill whoever stands beneath, Aldren included, and stay on the floor, so everyone then walks around them. Rebels who chase Aldren up to the loft pass right under them.

## Course of the mission

1. A bunch of keys hangs on a nail beside the bars. Held in hand (key 2 once taken), it opens the houses along the streets.
2. Eleven houses can be opened, with 0 to 3 rebels in each, 13 in all. Opening a door alarms those inside. In houses 3, 5 and 9 a guard dog has already killed the rebels, 6 in all, and attacks when the door opens. The first house, at the west end of the quay, holds a crossbow.
3. Food on the tables heals: bread 3, blood sausage 4, chicken 6.
4. When the 18 living rebels are dead, their leader, the old fisherwoman, appears at the end of the pier. Shooting her fails the mission. Walking up to her starts a talk, which ends with the choice to arrest her or let her go. The choice is kept in `app.story["fisherwoman"]` for later acts.

## Experience

| Deed | XP |
|---|---|
| Each rebel or dog that dies, whoever killed it | 1 |
| The crates kill at least one enemy | 20 |
| The crates kill five or more | 2 more for each of them |
| The bars are raised and one of those dogs attacks a rebel | 20 |
| The mission is completed without hitting any enemy with the sword or the crossbow, so only dogs and crates killed the rebels | 74 |

The rebels found dead in the houses give nothing. A second letter at the end of the mission lists what Aldren earned. The total is kept in `app.experience` and goes on to the next mission. A mission that is tried again begins with what Aldren had before it; a new game begins at 0. The points are set in `deeds.py`.

## Changing the level

`SaltgateDocks.blend` is generated, so change `build_docks.py` and run it in Blender:

```text
blender -b --factory-startup -P acts/act1/saltgate_docks/build_docks.py
```

Object names tell the game what to do with them:

| Name | Meaning |
|---|---|
| `Solid_*` | Drawn, and blocks the player |
| `Decor_*` | Only drawn |
| `Start_Player` | Where the player begins |
| `Way_*` | A point on the paths that enemies follow when they cannot see their target; points in sight of each other are joined by themselves |
| `Keys` | Where Aldren reaches for the keys; `Decor_Keys` disappears when he takes them |
| `TrapLoad`, `TrapCrate_*`, `TrapHook`, `TrapRope*`, `TrapLever` | The hanging platform, its crates, the rope and the lever that drops them |
| `Detour_*` | Points on the paths around the fallen crates, used once they have landed |
| `Lever` | The pivot of the lever; `Decor_LeverHandle` turns around it and `Solid_AnnexBars` goes up |
| `Light_*` | A lantern light; each object is lit by the moon and its four nearest lanterns |
| `Door_*`, `Solid_Door_*`, `Solid_Room_*`, `HouseLight_*` | A house: its door, what is inside and its lamp. The inside is drawn and lit only after the door opens |
| `HouseRebel_<house>_*`, `HouseDog_<house>` | A rebel or a dog who stays shut in until that door opens |
| `DeadRebel_<house>_*` | A rebel who is already dead; number 2 lies on his face |
| `Food_<kind>_<house>_*` | Something to eat; house 0 means outside the houses |
| `Crossbow`, `KeyRing`, `Fisherwoman` | The crossbow on its table, the middle of the key ring, the place of the rebel leader |
| `CorridorRebel_*`, `StreetRebel_*`, `Dog_*` | Where a rebel or a dog stands, and which way he faces |
| `Rebel_1`–`Rebel_5`, `DockGuard`, `Dark_*` | Places for the next steps; not used yet |

## Controls

| Key | Action |
|---|---|
| W A S D, mouse | Run and look |
| Shift, Ctrl or C | Walk, crouch |
| 1 to 9, 0 | Use the item in that belt slot; the sword is in slot 1, keys and crossbow take the next free slots |
| Left mouse | Cut, then thrust, with the sword; shoot with the crossbow, which Aldren reloads himself; turn the key with the keys in hand |
| Right mouse (hold) | Block |
| F, G, Q | Lunge, feint, parry with a riposte |
| X | Dodge back, or aside with A or D |
| Space | Jump |
| E | Pull the lever, take things, eat, unlock a door, continue a talk |
| V, Esc | Change view, menu |

## Code

- `saltgate_docks.py`: the mission, its light and mist. `dog_cage.py`: the bars and their lever. `crate_trap.py`: the falling crates and the rope. `deeds.py`: what earns experience in this mission. `rebel_leader.py`, `finale.py`: the fisherwoman, the talk and both endings.
- `houses.py`, `hoist.py`: the houses and the hanging crates with their pulleys and cabinet, used by `build_docks.py` in Blender. Change the number of rebels in a house in `street_houses`, and which houses a dog got into (`mauled`).
- `game/field_mission.py`: a mission played on foot as Aldren: the sky, the player, fighting, doors, food and what E does. `SaltgateDocks` and `Tollhouse` extend it. `game/plot.py`: the story of a mission, such as a talk that holds the player. `game/deeds.py`: what earns XP in every mission.
- `game/modelling`: shared by the level builders in Blender: materials, boxes and tubes, houses, food, the key ring.
- `game/mission.py`: what every mission shares: opening letter, start, pause, help and end. A mission extends `Mission` and passes it the message and the objectives of its letter.
- `game/experience.py`: the points and their summary.
- `game/letter.py`: the letter. Its parchment is drawn by `game/build_parchment.py`, run in Blender like the level.
- `game/level.py`, `game/lighting.py`: the place and its lanterns.
- `game/battle.py`: who fights whom, and how many attack at once. `game/combatant.py`, `game/hero.py`, `game/enemy.py`: health, blows and behaviour of Aldren, rebels and dogs.
- `game/walker.py`, `game/pathways.py`, `game/sight.py`: how enemies move, find their way and see.
- `game/hud.py`: the health bar and the prompt. `game/belt.py` and `game/belt_bar.py`: the ten belt slots and how they are drawn. `game/conversation.py`: talks and choices. `game/voice.py`: plays the recording of a `Line` when its `mp3` file exists (path from the project root); a line without one is text only. `duration` is the length of the recording in seconds: when it is over, the talk goes on by itself. A line without a recording waits for E. `game/houses.py`: doors that open. `game/archery.py`: aiming and bolts. `game/lever.py`: a lever on a wall. `game/usable.py`: anything Aldren can use with E.
- `game/build_icons.py`: draws the belt pictures in Blender from the real sword, crossbow and keys.
- `game/player.py`, `game/avatar.py`, `game/view.py`, `game/controls.py`: how the player moves, Aldren's body, the camera (from behind or through his eyes) and the keys.
- `game` is shared by all missions. Speeds, heights and mouse sensitivity are set in the `__init__` methods.
