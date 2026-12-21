# Ravenmoor Abbey

The third mission of Act I, as a grey-box. It opens with a Lantern Warden and two Crown soldiers, who talk to Aldren, fight three rebels on the road together, then run to the main gate and die on a mine. 18 more rebels and 3 dogs guard the abbey, and the infirmary is full of people sick with the Greying. Caelan sits in a closed room beside it, and Aldren decides whether to bring him in or help him escape. Ser Mara Venn stays back on the road and covers the squad and Aldren with her crossbow, shooting any Unbound or dog that chases them. After the talk with Caelan she shoots burning bolts at the church roof from the orchard and sets the abbey on fire, and Caelan walks out with Aldren. The Order kills him with his kill-rune, unless Aldren has read the old page in the library and brings him to the leaded cell within 150 seconds. At the end the Order speaks Aldren's word too, and it fails. Flames hurt everyone who stands in them. Three victims of the Greying lie on the tombs in the crypt, and Aldren speaks when he first sees them. Two churchmen pray over them and answer once, when the player clicks one of them. The altar only has a remark. The whole plan is in [`docs/act1-3-ravenmoor-plan.md`](../../../docs/act1-3-ravenmoor-plan.md).

To start with this mission, run `main.py w 3` and choose New Game.

## The ways in

1. **The gate.** It looks like the straight way in, but it is mined: whoever steps into the passage dies, and everyone within 7 m with him. The mine works every time, from both sides. Sparks jump from the sides of the passage as a warning. The dead Lantern Warden carries 20 silver and one of his soldiers 1; the blast throws them clear of the passage, so search them from outside it.
2. **The drain.** Stairs in a low stone frame on the moor, north of the path. The tunnel ends in the crypt, and stairs lead up beside the altar.
3. **The breach.** Follow the abbey wall south and around the corner. Over the rubble, then through the refectory or the infirmary into the cloister.

The tower behind the graveyard leads up to the church loft. A cell lined with lead is hidden behind the crates at the east end of the crypt. When the fire breaks out, beams block the door between the library and the church.

## Changing the level

`RavenmoorAbbey.blend` is generated, so change the builder and run it in Blender:

```text
blender -b --factory-startup -P acts/act1/ravenmoor_abbey/build_abbey.py
```

`build_abbey.py` makes the moor, the walls, the drain and the markers, `abbey_church.py` the church with its tower and crypt, and `cloister.py` the cloister and the rooms around it. In the game, `assault.py` holds the talk and the storming of the gate, `gate_mine.py` the mine, `worship.py` the churchmen, `infirmary.py` the sick and their carers, `reunion.py` Caelan's door, the choice, the rescue and the kill-runes with the words in `reunion_lines.py`, `abbey_fire.py` the fire, and `fire_setter.py` Mara Venn. The rebels know about the mine and never take the gate. Object names mean the same as at the [docks](../saltgate_docks/README.md), and these are new:

| Name | Meaning |
|---|---|
| `Altar` | Where the altar is searched |
| `Caelan` | Where Caelan sits |
| `SickroomDoor` | The door of his room. It opens once Aldren has seen the crates of Mercy and spoken to the woman |
| `Mara` | Where Ser Mara Venn waits with the squad |
| `MaraPost` | Where she shoots from in the orchard |
| `MaraExit` | Where she leaves the orchard |
| `RoofFire_*` | Where her burning bolts hit the roof |
| `LeadPage` | The old page in the library that tells of the cell |
| `LeadCell` | The middle of the leaded cell |
| `Flame_*` | What burns from the start |
| `Blaze_*` | What catches fire after the talk with Caelan, in this order, one every 2 seconds |
| `Collapse` | The library door that falling beams (`Solid_Collapse`) block |
| `Mercy` | Where the crates of Mercy are seen |
| `Warden`, `Soldier_*` | Where the Warden and the Crown soldiers stand at the start |
| `RoadRebel_*` | The three rebels on the road, in the order the squad attacks them |
| `Rally_*` | Where the squad gathers before it runs to the gate |
| `Mine` | The middle of the mined gate |
| `Monk_*` | Where the churchmen pray |
| `AbbeyRebel_*`, `AbbeyDog_*` | Where the rebels and their dogs stand guard |
| `Bed_*` | Where the feet of a patient lie |
| `Carer_*`, `Sick_*` | Where the people on their feet in the infirmary stand |
| `Victim_*` | Where the feet of a dead body lie, on top of a tomb. The head points where the marker faces |
