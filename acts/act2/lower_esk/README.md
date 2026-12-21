# Act II.1 - Lower Esk

The first mission of Act II and the start of the hub city.

- Opening cut-scene: Ser Gunnar Hollis and Ser Mara Venn by the smoking ruin of Ravenmoor talk about the Vey brothers' treason, the fire Mara set, and the failed kill-rune. Mara's lines follow the Act I outcome (`caelan_choice`, `caelan`).
- Arrival cut-scene: Aldren walks through the gate of Lower Esk and talks to himself: the city, the origin of the Greying, and Caelan - hiding if he was saved, remorse if he was turned in, failure if he died fleeing.
- After that the objectives letter opens and the street is free to walk.
- Contacts (`game/contact.py`), each talked to with E, with a greeting on the first visit, a short line on later visits, three questions and a farewell:
  - Brother Ilsen at the catacomb door, east end of the street: the old tunnels and the fresh Greying dead in the catacombs.
  - Tessaly Ruhn under the tavern sign: passes and seals, and the papers she wants from the Chancery.
  - Master Oduvar at his forge in the south-west corner of the square: kill-runes, why Aldren's failed, black-market grafts.
- No quests, enemies or deals yet: the contacts only talk.
- Catacombs under the crypt house at the east end of the street (south side, door next to Ilsen): stairs down to a tuff hall with pillars, bone niches and four biers. Seven fresh Greying dead lie on the biers and the floor, only patched or crusted, not stone. Aldren remarks on them the first time he reaches the bottom.
- Town walls and houses use warm sandstone and ochre plaster (`sandstone`, `ochreplaster`, `tuff` in `game/modelling/materials.py`), so Esk doesn't look like the grey abbey. The Ravenmoor ruin of the opening keeps grey stone.

Build the level after changing markers:

    blender -b --factory-startup --python-exit-code 1 -P acts/act2/lower_esk/build_lower_esk.py

Console shortcuts (TAB): `level2.1 option A` (Caelan turned in, died), `level2.1 option B` (helped to escape, died), `level2.1 option C` (saved, hiding). Or start with `main.py w 4`.

All voiced lines use the stub `acts/act1/ravenmoor_abbey/resources/disturb.mp3`.
