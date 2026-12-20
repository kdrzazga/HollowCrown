# Saltgate Docks

The first mission of Act I, as a grey-box: simple shapes to settle scale, routes and speed. Seven rebels stand in the east corridor and six guard dogs wait behind the bars at its end. Two more guard the street north of the warehouse yard: one in the middle of it and one behind the corner of the yard wall. The rebels ignore Aldren until he draws his sword in their sight or hits one of them.

## Ways into the warehouse

| Route | Where |
|---|---|
| Front gate | Through the walled yard, on the west side |
| Water | Stairs at the quay edge, along the jetty, then crouch under the low gate |
| Bunkroom | Further along the jetty, up the steps by the lantern, then crouch through the low entrance |
| Side door | Around the yard by the street, in the north alley |

Inside, stairs lead to a loft with the fisherwoman's room. A door in the east wall opens on a corridor that ends at the dog cage. The storeroom is on its north side and the bunkroom on its south side. A lever on the bunkroom's north wall raises the bars. The dogs then attack whoever is nearest, rebels and Aldren alike. Falling into the harbour puts the player back on the last firm ground.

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
| `Lever` | The pivot of the lever; `Decor_LeverHandle` turns around it and `Solid_AnnexBars` goes up |
| `Light_*` | A lantern light; each object is lit by the moon and its four nearest lanterns |
| `CorridorRebel_*`, `StreetRebel_*`, `Dog_*` | Where a rebel or a dog stands, and which way he faces |
| `Rebel_1`–`Rebel_5`, `Fisherwoman`, `DockGuard`, `Dark_*` | Places for the next steps; not used yet |

## Controls

| Key | Action |
|---|---|
| W A S D, mouse | Run and look |
| Shift, Ctrl or C | Walk, crouch |
| 1 | Draw or sheathe the sword; 2 to 9 are free for later weapons, set in `Hero.weapons` |
| Left mouse | Cut, then thrust, with the sword drawn |
| Right mouse (hold) | Block |
| F, G, Q | Lunge, feint, parry with a riposte |
| X | Dodge back, or aside with A or D |
| Space | Jump |
| E | Use the lever |
| V, Esc | Change view, menu |

## Code

- `saltgate_docks.py`: the mission, its light and mist. `dog_cage.py`: the lever and the bars.
- `game/mission.py`: what every mission shares: opening letter, start, pause, help and end. A mission extends `Mission` and passes it the message and the objectives of its letter.
- `game/letter.py`: the letter. Its parchment is drawn by `game/build_parchment.py`, run in Blender like the level.
- `game/level.py`, `game/lighting.py`: the place and its lanterns.
- `game/battle.py`: who fights whom, and how many attack at once. `game/combatant.py`, `game/hero.py`, `game/enemy.py`: health, blows and behaviour of Aldren, rebels and dogs.
- `game/walker.py`, `game/pathways.py`, `game/sight.py`: how enemies move, find their way and see.
- `game/hud.py`: the health bar and the prompt.
- `game/player.py`, `game/avatar.py`, `game/view.py`, `game/controls.py`: how the player moves, Aldren's body, the camera (from behind or through his eyes) and the keys.
- `game` is shared by all missions. Speeds, heights and mouse sensitivity are set in the `__init__` methods.
