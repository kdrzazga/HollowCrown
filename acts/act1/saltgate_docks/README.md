# Saltgate Docks

The first mission of Act I, as a grey-box: simple shapes to settle scale, routes and speed. There are no people in it yet.

## Ways into the warehouse

| Route | Where |
|---|---|
| Front gate | Through the walled yard, on the west side |
| Water | Stairs at the quay edge, along the jetty, then crouch under the low gate |
| Side door | Around the yard by the street, in the north alley |

Inside, stairs lead to a loft with the fisherwoman's room. Falling into the harbour puts the player back on the last firm ground.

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
| `Light_*` | A lantern light; the renderer allows four |
| `Rebel_1`–`Rebel_5`, `Fisherwoman`, `DockGuard`, `Dark_*` | Places for the next steps; not used yet |

## Code

- `saltgate_docks.py`: the mission, its light and mist.
- `game/level.py`, `game/player.py`, `game/controls.py`: shared by all missions. Speeds, heights and mouse sensitivity are set in the `__init__` methods.
