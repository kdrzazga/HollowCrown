# Saltgate Docks on the Commodore 64

The first mission seen from above, for a PAL C64. `saltgate.prg` is the finished program.

## Controls

Joystick in port 2, or W A S D and Space.

| Action | How |
|---|---|
| Swing the sword | Button |
| Pull a lever | Button, facing the lever |
| Open a door | Walk into it; houses need the keys |
| Take food or keys | Walk over them |

## How it works

- **Enemies:** 18 rebels and 7 dogs. The position, health and state of all 25 are kept in tables and updated all the time. Sprite 0 is Aldren; the other seven go to whoever is on screen. An enemy cannot walk into view while all seven are taken. If the view moves onto an eighth, he stays hidden and harmless and backs away until a sprite is free.
- **Buildings:** a room is dark until one of its doors is opened.
- **Floor trap:** the lever in the north-west of the warehouse opens the floor inside the front gate. Whoever stands there falls. Afterwards enemies walk around the hole, but Aldren can still fall in. A narrow ledge along the wall stays.
- **Dog cage:** the lever in the wall by the bars lets four dogs out. They attack rebels and Aldren alike.
- **Ending:** when all rebels are dead, the fisherwoman waits on the pier. The upper 15 rows of `end.kla` are shown above the captions (`PICTURE_ROWS` in `saltgate.asm`; the picture needs a black background). The last page advertises the PC version.

## Building

```text
python build_assets.py
java -jar KickAss.jar saltgate.asm -o saltgate.prg
```

`build_assets.py` draws the map, characters and sprites into `build/`, with PNG previews. It stops if more than seven enemies could be seen at once at their starting places, or if a room cannot be reached.

| File | Contents |
|---|---|
| `saltgate.asm` | Constants, start, main loop, raster interrupts, input, memory layout |
| `world.asm` | Map, rooms, doors, levers |
| `people.asm` | Aldren, enemies, fighting, path finding, sprite slots |
| `screen.asm` | Scrolling, sprites, status lines, sounds, text pages |
| `text.asm` | All texts |

Health, damage and speeds are constants at the top of `saltgate.asm`.
