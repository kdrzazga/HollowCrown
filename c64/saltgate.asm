#import "build/constants.asm"

.var ending = LoadBinary("end.kla", BF_KOALA)

.encoding "screencode_mixed"

.const WOMAN = ENEMIES
.const PLAYER = ENEMIES + 1
.const ENTITIES = ENEMIES + 2
.const SLOTS = 7
.const NONE = $ff
.const DOG = 0
.const REBEL = 1
.const LADY = 2
.const KNIGHT = 3

.const HERO_HEALTH = 100
.const REBEL_HEALTH = 45
.const DOG_HEALTH = 50
.const SWORD_DAMAGE = 25
.const BRAWL_DAMAGE = 14
.const HERO_SPEED = 3
.const HERO_SLANT_SPEED = 2
.const REBEL_SPEED = 2
.const DOG_SPEED = 3
.const RETREAT_SPEED = 4
.const BODY = 5
.const REACH = 20
.const HIT_REACH = 24
.const STRIKE_TIME = 9
.const STRIKE_MOMENT = 5
.const BITE_TIME = 10
.const BITE_MOMENT = 4
.const REST_TIME = 30
.const STUN_TIME = 7
.const TRAIL_TIME = 40
.const MESSAGE_TIME = 110
.const HOUSE_ROOM = 4

.const SCREEN_A = $8000
.const SCREEN_B = $8400
.const PLAIN = $4000
.const LIVE = $6000
.const SCENT = $e000
.const PICTURE_ROWS = 15
.const PICTURE_CELLS = PICTURE_ROWS * 40
.const PICTURE_SCREEN = $5c00
.const PICTURE_BITMAP = $6000
.const VIEW_ROW = 4
.const VIEW_ROWS = 21
.const CAM_MAX_X = MAP_W * 16 - 304
.const CAM_MAX_Y = MAP_H * 16 - 161

.const PLAYING = 0
.const READING = 1
.const CURTAIN = 2

.const DIED = 1
.const FELL = 2
.const MURDER = 3
.const TALK = 4

.const PAD_UP = 1
.const PAD_DOWN = 2
.const PAD_LEFT = 4
.const PAD_RIGHT = 8
.const PAD_FIRE = 16

.label map = $02
.label scr = $04
.label page = $06
.label temp = $08
.label temp2 = $09
.label me = $0a
.label qx = $0c
.label qy = $0e
.label tile_x = $10
.label tile_y = $11
.label nx = $12
.label ny = $14
.label mvx = $16
.label mvy = $17
.label blocked = $18
.label bump_tile = $19
.label bump_x = $1a
.label bump_y = $1b
.label gx = $1c
.label gy = $1e
.label sgx = $20
.label sgy = $21
.label adx = $22
.label ady = $23
.label cam_x = $24
.label cam_y = $26
.label pad = $28
.label old_pad = $29
.label digit = $2a
.label tick = $2b
.label frames = $2c
.label ready = $2d
.label text_mode = $2e
.label front = $2f
.label dirty = $30
.label seed = $31
.label best = $32
.label chosen = $33
.label speed = $34
.label row_count = $35
.label char_row = $36
.label tile_column = $37
.label odd_column = $38
.label amount = $39
.label game_over = $3a
.label strike = $3b
.label scent_step = $3c
.label trap_open = $3d
.label cage_open = $3e
.label have_keys = $3f
.label rebels_left = $40
.label dogs_left = $41
.label message_time = $42
.label hud_dirty = $43
.label hud_colour = $44
.label drawn_x = $45
.label drawn_y = $46
.label old_x = $47
.label old_y = $49
.label room = $4b
.label painting = $4c
.label victim = $4d
.label hinted = $4e
.label hurt = $4f
.label game_d016 = $50
.label game_d018 = $51
.label hud_d018 = $52
.label split_first = $53
.label split_dark = $54
.label split_last = $55
.label new_d016 = $56
.label new_d018 = $57
.label new_first = $58
.label new_dark = $59
.label new_last = $5a
.label moving = $5b
.label own_age = $5c
.label other = $5d
.label walked = $5e
.label picture = $5f
.label line = $60
.label chapter = $76

BasicUpstart2(start)

start:
    sei
    lda #$35
    sta $01
    ldx #$ff
    txs
    cld
    lda #$7f
    sta $dc0d
    sta $dd0d
    lda $dc0d
    lda $dd0d
    lda #$ff
    sta $dc02
    lda #0
    sta $dc03
    lda $dd02
    ora #3
    sta $dd02
    lda $dd00
    and #$fc
    ora #1
    sta $dd00
    lda #<irq_bottom
    sta $fffe
    lda #>irq_bottom
    sta $ffff
    lda #<ignore
    sta $fffa
    lda #>ignore
    sta $fffb
    lda #0
    sta $d020
    sta $d021
    sta $d015
    sta $d017
    sta $d01d
    sta ready
    sta frames
    sta picture
    sta pad
    sta old_pad
    lda #$ff
    sta $d01c
    lda #12
    sta $d022
    lda #9
    sta $d023
    lda #10
    sta $d025
    lda #15
    sta $d026
    lda #1
    sta text_mode
    lda #$a7
    sta seed
    ldx #$18
    lda #0
!:  sta $d400,x
    dex
    bpl !-
    lda #15
    sta $d418
    lda #$1b
    sta $d011
    lda #252
    sta $d012
    lda #1
    sta $d01a
    lda #$ff
    sta $d019
    cli

title:
    lda #<title_page
    ldy #>title_page
    jsr show_page
    lda #<letter_page
    ldy #>letter_page
    jsr show_page
play:
    jsr reset_level
    jsr enter_game

game_loop:
    lda ready
    bne game_loop
    lda frames
    cmp #2
    bcc game_loop
    lda #0
    sta frames
    inc tick
    jsr read_input
    jsr survey
    jsr update_player
    jsr place_camera
    jsr release_slots
    ldx #0
!:  stx me
    jsr update_enemy
    ldx me
    inx
    cpx #ENEMIES + 1
    bne !-
    jsr meet_woman
    jsr fade_message
    lda hud_dirty
    beq !+
    jsr draw_status
!:  jsr prepare_sprites
    jsr prepare_view
    lda #1
    sta ready
    lda game_over
    beq game_loop
    jmp finish

finish:
    ldx #30
!:  jsr wait_frame
    dex
    bne !-
    lda game_over
    cmp #TALK
    beq talk
    cmp #FELL
    beq fell
    cmp #MURDER
    beq murder
    lda #<death_page
    ldy #>death_page
    jmp retry
fell:
    lda #<fall_page
    ldy #>fall_page
    jmp retry
murder:
    lda #<murder_page
    ldy #>murder_page
retry:
    jsr show_page
    jmp play

talk:
    jsr raise_picture
    ldx #0
!:  stx chapter
    lda talk_low,x
    ldy talk_high,x
    jsr show_page
    ldx chapter
    inx
    cpx #TALK_PAGES
    bne !-
    lda #<choice_page
    ldy #>choice_page
    jsr print_page
choose:
    jsr wait_frame
    jsr read_input
    lda pad
    and #PAD_UP
    bne arrest
    lda pad
    and #PAD_DOWN
    bne release
    lda digit
    cmp #1
    beq arrest
    cmp #2
    beq release
    bne choose
arrest:
    lda #<arrest_page_1
    ldy #>arrest_page_1
    jsr show_page
    lda #<arrest_page_2
    ldy #>arrest_page_2
    jsr show_page
    lda #<arrest_page_3
    ldy #>arrest_page_3
    jmp farewell
release:
    lda #<release_page_1
    ldy #>release_page_1
    jsr show_page
    lda #<release_page_2
    ldy #>release_page_2
    jsr show_page
    lda #<release_page_3
    ldy #>release_page_3
farewell:
    jsr show_page
    lda #0
    sta picture
    lda #<advert_page
    ldy #>advert_page
    jsr show_page
    jmp title

ignore:
    rti

irq_bottom:
    pha
    txa
    pha
    tya
    pha
    lda #$ff
    sta $d019
    inc frames
    lda #$1b
    sta $d011
    lda #$c8
    sta $d016
    lda text_mode
    beq !game+
    lda #$06
    sta $d018
    lda #0
    sta $d021
    sta $d015
    lda picture
    beq !plain+
    lda $dd00
    and #$fc
    ora #2
    sta $dd00
    lda #$3b
    sta $d011
    lda #$d8
    sta $d016
    lda #$78
    sta $d018
    lda #51 + PICTURE_ROWS * 8 - 1
    sta $d012
    lda #<irq_captions
    sta $fffe
    lda #>irq_captions
    sta $ffff
    jmp irq_done
!plain:
    lda text_mode
    cmp #CURTAIN
    bne !+
    lda #$0b
    sta $d011
!:  lda #252
    sta $d012
    jmp irq_done
!game:
    lda ready
    beq !keep+
    ldx #7
!:  txa
    asl
    tay
    lda sprite_x,x
    sta $d000,y
    lda sprite_y,x
    sta $d001,y
    lda sprite_pointer,x
    sta SCREEN_A + $3f8,x
    sta SCREEN_B + $3f8,x
    lda sprite_colour,x
    sta $d027,x
    dex
    bpl !-
    lda sprite_high
    sta $d010
    lda sprite_on
    sta $d015
    lda new_d016
    sta game_d016
    lda new_d018
    sta game_d018
    and #$f0
    ora #$06
    sta hud_d018
    lda new_first
    sta split_first
    lda new_dark
    sta split_dark
    lda new_last
    sta split_last
    lda #0
    sta ready
!keep:
    lda hud_d018
    sta $d018
    lda hud_colour
    sta $d021
    lda #$ff
    sta $d01b
    lda #76
    sta $d012
    lda #<irq_top
    sta $fffe
    lda #>irq_top
    sta $ffff
irq_done:
    pla
    tay
    pla
    tax
    pla
    rti

irq_captions:
    pha
    txa
    pha
    tya
    pha
    lda #$ff
    sta $d019
!:  lda $d012
    cmp #51 + PICTURE_ROWS * 8
    bcc !-
    lda #$1b
    sta $d011
    lda #$c8
    sta $d016
    lda #$06
    sta $d018
    lda $dd00
    and #$fc
    ora #1
    sta $dd00
    lda #252
    sta $d012
    lda #<irq_bottom
    sta $fffe
    lda #>irq_bottom
    sta $ffff
    jmp irq_done

irq_top:
    pha
    txa
    pha
    tya
    pha
    lda #$ff
    sta $d019
!:  lda $d012
    cmp #79
    bcc !-
    lda split_first
    sta $d011
    ldx game_d016
    ldy game_d018
    ora #$40
    sta temp_split
!:  lda $d012
    cmp #82
    bcc !-
    stx $d016
    lda temp_split
    sta $d011
    lda #0
    sta $d021
    sty $d018
!:  lda $d012
    cmp #84
    bcc !-
    lda split_dark
    sta $d011
!:  lda $d012
    cmp #89
    bcc !-
    ldx #8
!:  dex
    bne !-
    lda split_last
    sta $d011
    lda #0
    sta $d01b
    lda #252
    sta $d012
    lda #<irq_bottom
    sta $fffe
    lda #>irq_bottom
    sta $ffff
    jmp irq_done

temp_split: .byte 0

wait_frame:
    lda frames
!:  cmp frames
    beq !-
    rts

read_input:
    lda pad
    sta old_pad
    lda #$ff
    sta $dc00
    lda $dc00
    eor #$ff
    and #$1f
    sta pad
    lda #0
    sta digit
    lda #$fd
    sta $dc00
    lda $dc01
    sta temp
    lda temp
    and #$02
    bne !+
    lda #PAD_UP
    jsr press
!:  lda temp
    and #$04
    bne !+
    lda #PAD_LEFT
    jsr press
!:  lda temp
    and #$20
    bne !+
    lda #PAD_DOWN
    jsr press
!:  lda #$fb
    sta $dc00
    lda $dc01
    and #$04
    bne !+
    lda #PAD_RIGHT
    jsr press
!:  lda #$7f
    sta $dc00
    lda $dc01
    sta temp
    and #$10
    bne !+
    lda #PAD_FIRE
    jsr press
!:  lda temp
    and #$01
    bne !+
    lda #1
    sta digit
!:  lda temp
    and #$08
    bne !+
    lda #2
    sta digit
!:  lda #$ff
    sta $dc00
    rts
press:
    ora pad
    sta pad
    rts

random:
    lda seed
    asl
    bcc !+
    eor #$1d
!:  sta seed
    rts

#import "world.asm"
#import "people.asm"
#import "screen.asm"
#import "text.asm"

#import "build/tables.asm"

.pc = * "End of code"
.errorif * > PLAIN, "Code runs into the map"

* = PLAIN "Map"
    .import binary "build/tilemap.bin"

* = $5500 "Picture colours"
picture_colours:
    .fill PICTURE_CELLS, ending.getColorRam(i)

* = PICTURE_SCREEN "Picture screen"
    .fill PICTURE_CELLS, ending.getScreenRam(i)
    .fill 40, 0

* = $8880 "Picture bitmap"
picture_bitmap:
    .fill PICTURE_CELLS * 8, ending.getBitmap(i)
    .fill 320, 0
.errorif ending.getBackgroundColor() != 0, "The picture needs a black background"

* = $8800 "Fisherwoman"
    .import binary "build/sprites.bin", 96 * 64

* = $a000 "Charset"
    .import binary "build/charset.bin"

* = $a800 "Sprites"
    .import binary "build/sprites.bin", 0, 96 * 64

* = $c000 "Variables" virtual
ex_low: .fill ENTITIES, 0
ex_high: .fill ENTITIES, 0
ey_low: .fill ENTITIES, 0
ey_high: .fill ENTITIES, 0
column_of: .fill ENTITIES, 0
row_of: .fill ENTITIES, 0
kind: .fill ENTITIES, 0
health: .fill ENTITIES, 0
present: .fill ENTITIES, 0
home: .fill ENTITIES, 0
facing: .fill ENTITIES, 0
awake: .fill ENTITIES, 0
angry: .fill ENTITIES, 0
target: .fill ENTITIES, 0
slot: .fill ENTITIES, 0
attack: .fill ENTITIES, 0
resting: .fill ENTITIES, 0
stunned: .fill ENTITIES, 0
trail: .fill ENTITIES, 0
wander: .fill ENTITIES, 0
stride: .fill ENTITIES, 0
occupant: .fill SLOTS, 0
revealed: .fill ROOMS, 0
sprite_x: .fill 8, 0
sprite_y: .fill 8, 0
sprite_pointer: .fill 8, 0
sprite_colour: .fill 8, 0
sprite_high: .byte 0
sprite_on: .byte 0
