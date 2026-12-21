# The Tollhouse

The second mission of Act I, as a grey-box. Aldren first talks to his brother Caelan, and Koobah joins Caelan as Aldren leaves. A Crown soldier waits for orders at the entrance, and 12 rebels and 2 dogs hold the houses. In the last room Koobah calls a bribed dock guard and two rebels, and runs away. The whole plan is in [`docs/act1-2-tollhouse-plan.md`](../../../docs/act1-2-tollhouse-plan.md).

To start with this mission, run `main.py w 2` and choose New Game. Or press Tab during a mission and type `level1.2 option A` (the fisherwoman was arrested) or `level1.2 option B` (she was let go).

## The way through

1. Aldren starts on the old toll road, 38 m from the row of houses. Walls and closed gates leave one way on: the open door of the first house.
2. Shop, then the cooper's workshop. Its only way out is upstairs, along the gallery.
3. An open yard, down the stairs and across.
4. A dark store. The cellar leads around it from one end to the other.
5. The last room. Koobah's guards come in through the outside door, which stays open. The keys on the nail open the Tollhouse behind it.
6. The ledger lies in the back room of the Tollhouse. Reading it completes the mission.

## Silver

The Crown soldier carries 8 silver and the bribed dock guard 10. Once they are dead, search them with E (`game/pockets.py`). The silver is kept when the mission is completed, and Master Oduvar takes it in Lower Esk.

## Changing the level

`Tollhouse.blend` is generated, so change the builder and run it in Blender:

```text
blender -b --factory-startup -P acts/act1/tollhouse/build_tollhouse.py
```

`build_tollhouse.py` makes the ground, walls, river and markers, `house_row.py` the five houses and `toll_building.py` the Tollhouse. Object names mean the same as at the [docks](../saltgate_docks/README.md), and these are new:

| Name | Meaning |
|---|---|
| `Exit_*`, `Solid_Exit_*` | A door that needs the keys but hides no room behind it |
| `Ledger`, `Decor_Ledger` | Where the ledger is read, and the book |
| `Soldier`, `SoldierExit`, `Advance_*` | Where the Crown soldier waits, where he goes when dismissed, and his way when he leads |
| `RowRebel_*`, `RowDog_*` | Rebels and their dogs |
| `Caelan`, `KoobahArrival` | Where Caelan waits, and where Koobah comes from |
| `HouseEntry` | Caelan and Koobah disappear when Aldren gets here |
| `LastRoomEntry`, `Koobah` | Koobah's scene starts when Aldren passes the first; the second is where Koobah stands |
| `Guard_*`, `Escape_*` | Where the dock guard (1) and the two rebels wait, and Koobah's way out |
| `KoobahMeeting` | Not used |
