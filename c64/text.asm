.macro Centred(row, words) {
    .errorif words.size() > 40, "Too long: " + words
    .byte row, floor((40 - words.size()) / 2)
    .text words
    .byte $ff
}

.macro Written(row, words) {
    .errorif words.size() > 38, "Too long: " + words
    .byte row, 1
    .text words
    .byte $ff
}

.macro PageEnd() {
    .byte $fe
}

.macro Message(words) {
    .errorif words.size() > 38, "Too long: " + words
    .text " " + words
    .fill 39 - words.size(), $20
}

opening_message: Message("Find a way into the warehouse.")
locked_message: Message("Locked. The keys hang by the dog cage.")
trap_message: Message("The floor gives way!")
cage_message: Message("The bars go up. The dogs are loose!")
keys_message: Message("You took the keys to the houses.")
hint_message: Message("More rebels hide behind locked doors.")
victory_message: Message("All fell. A woman waits on the pier.")

title_page:
    Centred(3, "H O L L O W   C R O W N")
    Centred(6, "Saltgate Docks")
    Written(10, "Joystick in port 2, or W A S D")
    Written(11, "and Space for the button.")
    Written(13, "Button      swing the sword,")
    Written(14, "            or pull a lever in front")
    Written(15, "Walk into   doors to open them,")
    Written(16, "            food and keys to take them")
    Written(18, "Rebels leave you alone until you")
    Written(19, "swing your sword in their sight.")
    Centred(23, "Press the button")
    PageEnd()

letter_page:
    Written(4, "Ser Aldren Vey,")
    Written(7, "Warehouses at the harbor were taken")
    Written(8, "over by rebels.")
    Written(11, "- Kill all rebels.")
    Written(12, "- Arrest their leader.")
    Centred(23, "Press the button")
    PageEnd()

talk_page_1:
    Written(16, "Aldren:")
    Written(17, "Crates with Mercy you stole are safe")
    Written(18, "now. They will be used to good cause.")
    Centred(23, "Press the button")
    PageEnd()

talk_page_2:
    Written(16, "The Fisherwoman:")
    Written(17, "Who do you think the elixir was")
    Written(18, "going to?")
    Centred(23, "Press the button")
    PageEnd()

talk_page_3:
    Written(16, "Aldren:")
    Written(17, "To the worthy. The Church decides who")
    Written(18, "they are.")
    Centred(23, "Press the button")
    PageEnd()

talk_page_4:
    Written(16, "The Fisherwoman:")
    Written(17, "Worthy! In my street the Greying")
    Written(18, "turned nine people to ash this winter.")
    Written(19, "We begged the Church for one bottle.")
    Written(20, "Nobody came.")
    Centred(23, "Press the button")
    PageEnd()

talk_page_5:
    Written(16, "The Fisherwoman:")
    Written(17, "So we took it, to give to the dying.")
    Written(18, "That is the whole of our heresy.")
    Centred(23, "Press the button")
    PageEnd()

talk_page_6:
    Written(16, "Aldren:")
    Written(17, "You broke the Crown's law. Your people")
    Written(18, "raised their clubs against me.")
    Centred(23, "Press the button")
    PageEnd()

talk_page_7:
    Written(16, "The Fisherwoman:")
    Written(17, "Fishermen and coopers, boy. They stood")
    Written(18, "between you and those crates because")
    Written(19, "their children are sick. Now they are")
    Written(20, "dead.")
    Centred(23, "Press the button")
    PageEnd()

talk_page_8:
    Written(16, "The Fisherwoman:")
    Written(17, "Look where the crates go next, and")
    Written(18, "count who drinks from them. Then tell")
    Written(19, "me you are on the right side.")
    Centred(23, "Press the button")
    PageEnd()

talk_page_9:
    Written(16, "The Fisherwoman:")
    Written(17, "You guard a locked door and never ask")
    Written(18, "who was left outside. I won't fight")
    Written(19, "you. Take me, or let me go.")
    Centred(23, "Press the button")
    PageEnd()

.var talk_pages = List().add(talk_page_1,talk_page_2,talk_page_3,talk_page_4,talk_page_5,talk_page_6,talk_page_7,talk_page_8,talk_page_9)
.label TALK_PAGES = 9
talk_low: .fill TALK_PAGES, <talk_pages.get(i)
talk_high: .fill TALK_PAGES, >talk_pages.get(i)

choice_page:
    Centred(17, "What will you do?")
    Written(19, "Up or 1       Arrest her")
    Written(21, "Down or 2     Let her go")
    PageEnd()

arrest_page_1:
    Written(16, "The Fisherwoman:")
    Written(17, "Then take me. But keep my question,")
    Written(18, "knight. It will be heavier than my")
    Written(19, "chains.")
    Centred(23, "Press the button")
    PageEnd()

arrest_page_2:
    Written(16, "Aldren:")
    Written(17, "You will answer to the Crown.")
    Centred(23, "Press the button")
    PageEnd()

arrest_page_3:
    Written(17, "The docks are quiet, and the old")
    Written(18, "fisherwoman sits in the Crown's cells.")
    Written(20, "You arrested the rebel leader.")
    Centred(23, "Press the button")
    PageEnd()

release_page_1:
    Written(16, "Aldren:")
    Written(17, "Go. Before the other Wardens come.")
    Centred(23, "Press the button")
    PageEnd()

release_page_2:
    Written(16, "The Fisherwoman:")
    Written(17, "The sea pays back what it is given,")
    Written(18, "boy. And so do I.")
    Centred(23, "Press the button")
    PageEnd()

release_page_3:
    Written(17, "The docks are quiet. A small boat")
    Written(18, "slipped out before dawn, and you told")
    Written(19, "no one.")
    Written(21, "You let the rebel leader go.")
    Centred(23, "Press the button")
    PageEnd()

advert_page:
    Centred(2, "This was only the first night.")
    Centred(5, "Play the whole story in 3D on your PC!")
    Centred(8, "H O L L O W   C R O W N")
    Written(11, "* Eight missions in three acts")
    Written(12, "* Catacombs, a masked ball, a dying")
    Written(13, "  capital and the mines below it")
    Written(14, "* Sword, axe, crossbow and bombs")
    Written(15, "* Sneak, talk or fight your way in")
    Written(16, "* People remember what you chose")
    Centred(19, "Who drinks the Mercy? Find out.")
    Centred(23, "Press the button")
    PageEnd()

death_page:
    Centred(9, "Aldren is dead.")
    Centred(12, "The docks stay in rebel hands.")
    Centred(23, "Press the button to try again")
    PageEnd()

fall_page:
    Centred(9, "Aldren fell through the hole.")
    Centred(12, "Nobody climbs out of that cellar.")
    Centred(23, "Press the button to try again")
    PageEnd()

murder_page:
    Written(8, "The old fisherwoman carried no weapon.")
    Written(9, "Whatever she knew died with her.")
    Written(12, "Take the rebel leader alive.")
    Centred(23, "Press the button to try again")
    PageEnd()
