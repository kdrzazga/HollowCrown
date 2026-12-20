# Ravenmoor Abbey

The third mission of Act I, as a grey-box. It opens with a Lantern Warden and two Crown soldiers, who talk to Aldren, storm the main gate and die on a mine. 18 rebels and 3 dogs guard the abbey, and the infirmary is full of people sick with the Greying. So far there is no Caelan, and the fire does no harm. Three victims of the Greying lie on the tombs in the crypt, and Aldren speaks when he first sees them. Two churchmen pray over them and answer once, when the player clicks one of them. Searching the altar completes the mission. The whole plan is in [`docs/act1-3-ravenmoor-plan.md`](../../../docs/act1-3-ravenmoor-plan.md).

To start with this mission, run `main.py w 3` and choose New Game.

## The ways in

1. **The gate.** It looks like the straight way in, but it is mined: whoever steps into the passage dies, and everyone within 7 m with him. The mine works every time, from both sides.
2. **The drain.** Stairs in a low stone frame on the moor, north of the path. The tunnel ends in the crypt, and stairs lead up beside the altar.
3. **The breach.** Follow the abbey wall south and around the corner. Over the rubble, then through the refectory or the infirmary into the cloister.

The tower behind the graveyard leads up to the church loft. A cell is hidden behind the crates at the east end of the crypt.

## Changing the level

`RavenmoorAbbey.blend` is generated, so change the builder and run it in Blender:

```text
blender -b --factory-startup -P acts/act1/ravenmoor_abbey/build_abbey.py
```

`build_abbey.py` makes the moor, the walls, the drain and the markers, `abbey_church.py` the church with its tower and crypt, and `cloister.py` the cloister and the rooms around it. In the game, `assault.py` holds the talk and the storming of the gate, `gate_mine.py` the mine, `worship.py` the churchmen and `infirmary.py` the sick and their carers. The rebels know about the mine and never take the gate. Object names mean the same as at the [docks](../saltgate_docks/README.md), and these are new:

| Name | Meaning |
|---|---|
| `Altar` | Where the altar is searched |
| `Caelan` | Where Caelan will wait. Not used yet |
| `Warden`, `Soldier_*` | Where the Warden and the Crown soldiers stand at the start |
| `Mine` | The middle of the mined gate |
| `Monk_*` | Where the churchmen pray |
| `AbbeyRebel_*`, `AbbeyDog_*` | Where the rebels and their dogs stand guard |
| `Bed_*` | Where the feet of a patient lie |
| `Carer_*`, `Sick_*` | Where the people on their feet in the infirmary stand |
| `Victim_*` | Where the feet of a dead body lie, on top of a tomb. The head points where the marker faces |
