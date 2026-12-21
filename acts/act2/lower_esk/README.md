# Act II.1 - Lower Esk

The first mission of Act II and the start of the hub city.

- Opening cut-scene: Ser Gunnar Hollis and Ser Mara Venn by the smoking ruin of Ravenmoor talk about the Vey brothers' treason, the fire Mara set, and the failed kill-rune. Mara's lines follow the Act I outcome (`caelan_choice`, `caelan`).
- Arrival cut-scene: Aldren walks through the gate of Lower Esk and talks to himself: the city, the origin of the Greying, and Caelan - hiding if he was saved, remorse if he was turned in, failure if he died fleeing.
- After that the objectives letter opens and the street is free to walk.
- Contacts (`game/contact.py`), each talked to with E, with a greeting on the first visit, a short line on later visits, three questions and a farewell:
  - Brother Ilsen at the catacomb door, east end of the street: the old tunnels and the fresh Greying dead in the catacombs.
  - Tessaly Ruhn under the tavern sign: passes and seals, and the papers she wants from the Chancery.
  - Master Oduvar at his forge in the south-west corner of the square: kill-runes, why Aldren's failed, black-market grafts.
- First quest, The Fresh Dead (`fresh_dead.py`), given by Brother Ilsen under "Can you guide me?":
  1. Examine three of the seven bodies with E (5 XP each): the woman on the westernmost bier, and two of the bodies on the floor. This also works before talking to Ilsen.
  2. After the third, two hired carriers come down the stairs and attack, once Aldren is at the bottom of the catacombs.
  3. Search a dead carrier for the Chancery writ (10 XP) and report to Ilsen.
  4. Tell him about the blue dust (40 XP, `story["ilsen"] = "trusted"`, whole map) or keep it back (20 XP, `"wary"`, upper tunnels only). The map is only a story flag so far.
- Finishing the quest banks the XP, so dying later doesn't undo it. Dying before that restarts the quest. The opening scenes play once per playthrough.
- Second quest, The Paper Trail (`paper_trail.py`), given by Tessaly Ruhn under "What do you want?":
  1. She gives Aldren a pass for the Chancery (`chancery.py`), the building next to the tavern sign. With it the sentry tolerates him in the front office. Without it, behind the counter, or with a weapon drawn, a sentry who sees him within 7 m attacks.
  2. Take the keys from the board behind the counter. The way round the right end and along the back wall is outside the sentry's view.
  3. Unlock the records room: the inner door faces the second sentry, the side door in the alley comes in behind the shelves. Ironhand breaks both doors without keys.
  4. Take the papers (10 XP): the Royal Alchemy Archive signed for the dead, and forty living people are listed for the next trial.
  5. Hand over everything (20 XP, `story["tessaly"] = "paid"`) or burn the names first (40 XP, `"respected"`). Never alarming a sentry earns 30 XP more; alarming them but killing none earns 15.
- Two of Tessaly's lines are lies that Truthsight reveals.
- All three quests share `game/errand.py`: offer, reminder, report, choice of endings, closing line. The seal for the Archive is only a story flag so far.
- Third quest, Cold Iron (`cold_iron.py`), given by Master Oduvar under "Can you make me stronger?":
  1. Go out through the gate to the wrecked wagon in the north-west corner of the moor (`moor.py`). Three wild dogs attack within 10 m of the dead Warden courier.
  2. Search the courier (10 XP): a bar of ley-iron, and a letter signed by the Ninth Bell.
  3. Choose what Oduvar does with the iron: work it into the grafts (3 Ley points and 10 XP, `story["oduvar"] = "strengthened"`), or read the kill-rune (40 XP, `"read"`), which shows it was cut false on purpose by the Ninth Bell. The Ley points are spent at the end of the act, like all others.
- Catacombs under the crypt house at the east end of the street (south side, door next to Ilsen): stairs down to a tuff hall with pillars, bone niches and four biers. Seven fresh Greying dead lie on the biers and the floor, only patched or crusted, not stone. Aldren remarks on them the first time he reaches the bottom.
- Town walls and houses use warm sandstone and ochre plaster (`sandstone`, `ochreplaster`, `tuff` in `game/modelling/materials.py`), so Esk doesn't look like the grey abbey. The Ravenmoor ruin of the opening keeps grey stone.

Build the level after changing markers:

    blender -b --factory-startup --python-exit-code 1 -P acts/act2/lower_esk/build_lower_esk.py

Console shortcuts (TAB): `level2.1 option A` (Caelan turned in, died), `level2.1 option B` (helped to escape, died), `level2.1 option C` (saved, hiding). Or start with `main.py w 4`.

All voiced lines use the stub `acts/act1/ravenmoor_abbey/resources/disturb.mp3`.
