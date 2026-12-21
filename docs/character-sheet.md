# Character sheet

Press **I** during a mission to open Aldren's sheet. The mission pauses while it is open.

## Ley points

At the end of Act I and Act II, all experience gained since the last act turns into Ley points, 1 point for every 25 XP. Leftover XP waits for the next act. The sheet opens by itself and the points can be spent there, and only there. After Act III the game ends, so there are two chances to spend in the whole game.

## Training

Five skills with ranks from 0 to 5. The next rank costs as many points as its number.

| Skill | Effect |
|---|---|
| Blade | Sword blows deal 15% more damage per rank |
| Crossbow | Bolts deal 15% more damage per rank |
| Shadow | Enemies notice Aldren from 8% shorter distances per rank |
| Vigor | 20 more health per rank |
| Tongue | Meant for extra dialogue choices. Nothing uses it yet |

## Grafts

Five slots from the scenario. Waking a slot costs 4 points and picks one of its two options for good. A second rank costs 3 more. The powers live in `game/graft_powers.py`.

| Graft | Rank I | Rank II |
|---|---|---|
| Soulsight (Eyes) | Z switches it on and off: enemies within 20 m glow through walls, amber when calm, red when alarmed | 40 m |
| Truthsight (Eyes) | A line marked `lie=True` shows "(Truthsight: a lie)" beside the speaker's name. So far two of Tessaly Ruhn's lines are | Same |
| Ironhand (Arms) | Breaks any locked door without keys | Sword blows can no longer be blocked. Throwing bodies is not built |
| Wardweave (Arms) | Half of all ranged blows miss Aldren. No enemy shoots yet | All of them miss |
| Stormstride (Legs) | Runs 20% faster. There is no hearing yet, so nothing is louder or quieter | 40% faster |
| Featherfall (Legs) | No damage from falls | Jumps 0.35 m higher |
| Shadowskin (Skin) | Unseen in darkness while crouching. Darkness means no lantern within 7 m. Enemies that are already fighting still see him | Also while walking |
| Ashward (Skin) | Nothing yet: nothing in the game spreads the Greying to Aldren | Same |
| Echo (Skull) | Looking at a person within 15 m shows their thought where the use prompt appears | 30 m, through walls |
| Dominion (Skull) | R on an enemy within 12 m: for 12 s it fights the rebels on Aldren's side, tinted blue. Then it rests for 40 s | 20 m, 24 s |

Falls are new with the grafts: a fall deeper than 3 m costs 12 health for every metre beyond that, unless Aldren has Featherfall.

The code is in `game/character_sheet.py` (rules and numbers) and `game/stats_screen.py` (the screen). `main.py` lists which act each mission belongs to in `mission_acts`.
