place_camera:
    sec
    lda ex_low + PLAYER
    sbc #152
    sta cam_x
    lda ex_high + PLAYER
    sbc #0
    sta cam_x + 1
    bpl !+
    lda #0
    sta cam_x
    sta cam_x + 1
!:  lda cam_x
    cmp #<(CAM_MAX_X + 1)
    lda cam_x + 1
    sbc #>(CAM_MAX_X + 1)
    bcc !+
    lda #<CAM_MAX_X
    sta cam_x
    lda #>CAM_MAX_X
    sta cam_x + 1
!:  sec
    lda ey_low + PLAYER
    sbc #80
    sta cam_y
    lda ey_high + PLAYER
    sbc #0
    sta cam_y + 1
    bpl !+
    lda #0
    sta cam_y
    sta cam_y + 1
!:  lda cam_y
    cmp #<(CAM_MAX_Y + 1)
    lda cam_y + 1
    sbc #>(CAM_MAX_Y + 1)
    bcc !+
    lda #<CAM_MAX_Y
    sta cam_y
    lda #>CAM_MAX_Y
    sta cam_y + 1
!:  rts

enter_game:
    lda #CURTAIN
    sta text_mode
    jsr wait_frame
    jsr wait_frame
    jsr place_camera
    lda #0
    sta front
    lda #1
    sta dirty
    sta hud_dirty
    ldx #0
!:  lda #$a0
    sta SCREEN_A,x
    sta SCREEN_B,x
    lda #0
    sta $d800,x
    inx
    cpx #160
    bne !-
    ldx #0
    lda #14
!:  sta $d800 + 160,x
    sta $d800 + 416,x
    sta $d800 + 672,x
    sta $d800 + 744,x
    inx
    bne !-
    lda #15
    sta hud_colour
    jsr survey
    jsr draw_status
    jsr prepare_sprites
    jsr prepare_view
    lda #1
    sta ready
    lda #0
    sta frames
    sta text_mode
    lda #<opening_message
    ldy #>opening_message
    jmp tell

prepare_view:
    lda cam_x + 1
    sta temp
    lda cam_x
    lsr temp
    ror
    lsr temp
    ror
    lsr temp
    ror
    sta tile_column
    lda cam_y + 1
    sta temp
    lda cam_y
    lsr temp
    ror
    lsr temp
    ror
    lsr temp
    ror
    sta char_row
    lda dirty
    bne !redraw+
    lda tile_column
    cmp drawn_x
    bne !redraw+
    lda char_row
    cmp drawn_y
    beq !scroll+
!redraw:
    lda tile_column
    sta drawn_x
    lda char_row
    sta drawn_y
    lda #0
    sta dirty
    lda front
    eor #1
    sta front
    jsr draw_view
!scroll:
    ldx front
    lda screen_setting,x
    sta new_d018
    lda cam_x
    and #7
    eor #$d7
    sta new_d016
    lda cam_y
    and #7
    tax
    lda first_setting,x
    sta new_first
    lda last_setting,x
    sta new_last
    ora #$40
    sta new_dark
    rts

screen_setting: .byte $08, $18
last_setting: .fill 8, $18 | ((90 - i) & 7)
first_setting: .fill 8, (90 - i) <= 86 ? $18 | ((90 - i) & 7) : $1d

draw_view:
    lda tile_column
    and #1
    sta odd_column
    lsr tile_column
    lda #160
    sta scr
    ldx front
    lda screen_page,x
    sta scr + 1
    lda #VIEW_ROWS
    sta row_count
    jsr load_tiles
!row:
    lda char_row
    and #1
    asl
    ora odd_column
    tax
    lda painter_low,x
    sta paint + 1
    lda painter_high,x
    sta paint + 2
paint:
    jsr paint_top_even
    clc
    lda scr
    adc #40
    sta scr
    bcc !+
    inc scr + 1
!:  dec row_count
    beq !done+
    inc char_row
    lda char_row
    and #1
    bne !row-
    jsr load_tiles
    jmp !row-
!done:
    rts

screen_page: .byte >SCREEN_A, >SCREEN_B
painter_low: .byte <paint_top_even, <paint_top_odd, <paint_bottom_even, <paint_bottom_odd
painter_high: .byte >paint_top_even, >paint_top_odd, >paint_bottom_even, >paint_bottom_odd

load_tiles:
    lda char_row
    lsr
    tay
    clc
    lda row_low,y
    adc tile_column
    sta map
    lda row_high,y
    adc #0
    sta map + 1
    ldy #20
    .for (var i = 20; i >= 0; i--) {
        lda (map),y
        sta line + i
        dey
    }
    rts

.macro PaintRow(odd, left, right) {
    ldy #0
    .if (odd == 1) {
        ldx line
        lda right,x
        sta (scr),y
        iny
    }
    .for (var i = odd; i < 20; i++) {
        ldx line + i
        lda left,x
        sta (scr),y
        iny
        lda right,x
        sta (scr),y
        iny
    }
    .if (odd == 1) {
        ldx line + 20
        lda left,x
        sta (scr),y
    }
    rts
}

paint_top_even: PaintRow(0, tile_tl, tile_tr)
paint_top_odd: PaintRow(1, tile_tl, tile_tr)
paint_bottom_even: PaintRow(0, tile_bl, tile_br)
paint_bottom_odd: PaintRow(1, tile_bl, tile_br)

slot_bit: .byte 1, 2, 4, 8, 16, 32, 64, 128
kind_pointer: .byte $e0, $c0, $20, $a0
kind_colour: .byte 8, 5, 4, 2
walk_frame: .byte 0, 1, 2, 1

prepare_sprites:
    lda #0
    sta sprite_on
    sta sprite_high
    lda health + PLAYER
    beq !+
    ldx #PLAYER
    ldy #0
    jsr place_sprite
!:  ldy #1
!next:
    ldx occupant - 1,y
    bmi !+
    jsr place_sprite
!:  iny
    cpy #SLOTS + 1
    bne !next-
    rts

place_sprite:
    sec
    lda ex_low,x
    sbc cam_x
    sta temp
    lda ex_high,x
    sbc cam_x + 1
    sta temp2
    clc
    lda temp
    adc #19
    sta sprite_x,y
    lda temp2
    adc #0
    beq !+
    lda sprite_high
    ora slot_bit,y
    sta sprite_high
!:  sec
    lda ey_low,x
    sbc cam_y
    clc
    adc #79
    sta sprite_y,y
    lda sprite_on
    ora slot_bit,y
    sta sprite_on
    sty other
    ldy kind,x
    lda kind_colour,y
    sta amount
    lda kind_pointer,y
    sta temp
    cpy #LADY
    beq !show+
    lda facing,x
    asl
    asl
    adc temp
    sta temp
    jsr pose
    clc
    adc temp
    sta temp
    lda stunned,x
    beq !show+
    lda #1
    sta amount
!show:
    ldy other
    lda temp
    sta sprite_pointer,y
    lda amount
    sta sprite_colour,y
    rts

pose:
    cpx #PLAYER
    bne !enemy+
    lda strike
    cmp #3
    bcs !blow+
    lda pad
    and #$0f
    beq !stand+
    bne !walk+
!enemy:
    lda attack,x
    beq !+
    cmp #7
    bcc !blow+
    bcs !stand+
!:  lda target,x
    bmi !stand+
    lda stunned,x
    bne !stand+
!walk:
    lda stride,x
    lsr
    lsr
    and #3
    tay
    lda walk_frame,y
    rts
!blow:
    lda #3
    rts
!stand:
    lda #1
    rts

.macro Label(position, words) {
    ldx #words.size() - 1
!:  lda text,x
    sta SCREEN_A + position,x
    sta SCREEN_B + position,x
    dex
    bpl !-
    jmp !+
text: .fill words.size(), words.charAt(i) | $80
!:
}

draw_status:
    lda #0
    sta hud_dirty
    Label(1, "Health")
    Label(30, "Rebels")
    Label(72, "Dogs")
    lda have_keys
    beq !+
    Label(41, "Keys")
!:  lda health + PLAYER
    clc
    adc #4
    ldx #$ff
!:  inx
    sec
    sbc #5
    bcs !-
    stx temp
    ldx #0
!:  lda #$20
    cpx temp
    bcc !full+
    lda #$a0
!full:
    sta SCREEN_A + 8,x
    sta SCREEN_B + 8,x
    inx
    cpx #20
    bne !-
    lda rebels_left
    ldy #37
    jsr draw_number
    lda dogs_left
    ldy #77
draw_number:
    ldx #$b0
!:  cmp #10
    bcc !+
    sbc #10
    inx
    bne !-
!:  ora #$b0
    sta SCREEN_A + 1,y
    sta SCREEN_B + 1,y
    txa
    sta SCREEN_A,y
    sta SCREEN_B,y
    rts

tell:
    sta scr
    sty scr + 1
    ldy #0
!:  lda (scr),y
    ora #$80
    sta SCREEN_A + 80,y
    sta SCREEN_B + 80,y
    iny
    cpy #40
    bne !-
    lda #MESSAGE_TIME
    sta message_time
    ldx me
    rts

fade_message:
    lda message_time
    beq !+
    dec message_time
    bne !+
    ldy #39
    lda #$a0
!clear:
    sta SCREEN_A + 80,y
    sta SCREEN_B + 80,y
    dey
    bpl !clear-
!:  ldx #15
    lda health + PLAYER
    cmp #30
    bcs !+
    ldx #10
!:  lda hurt
    beq !+
    dec hurt
    ldx #2
!:  stx hud_colour
    rts

.label SOUND_SWING = 0
.label SOUND_HIT = 1
.label SOUND_DOOR = 2
.label SOUND_TAKE = 3
.label SOUND_CRASH = 4
sound_pitch: .byte $50, $18, $08, $40, $04
sound_wave: .byte $81, $81, $21, $11, $81
sound_decay: .byte $15, $07, $09, $08, $0c

play_sound:
    tay
    lda #0
    sta $d404
    sta $d400
    sta $d406
    lda sound_decay,y
    sta $d405
    lda sound_pitch,y
    sta $d401
    lda sound_wave,y
    sta $d404
    rts

print_page:
    sta page
    sty page + 1
    lda picture
    beq !whole+
    jsr clear_captions
    jmp !line+
!whole:
    lda #CURTAIN
    sta text_mode
    jsr wait_frame
    jsr wait_frame
    ldx #0
!:  lda #$20
    sta SCREEN_A,x
    sta SCREEN_A + $100,x
    sta SCREEN_A + $200,x
    sta SCREEN_A + $2e8,x
    lda #15
    sta $d800,x
    sta $d900,x
    sta $da00,x
    sta $dae8,x
    inx
    bne !-
!line:
    ldy #0
    lda (page),y
    cmp #$fe
    beq !done+
    tax
    iny
    lda (page),y
    clc
    adc line_low,x
    sta scr
    lda line_high,x
    adc #0
    sta scr + 1
    lda #2
    jsr skip
    ldy #0
!:  lda (page),y
    cmp #$ff
    beq !end+
    sta (scr),y
    iny
    bne !-
!end:
    iny
    tya
    jsr skip
    jmp !line-
!done:
    lda #READING
    sta text_mode
    rts
skip:
    clc
    adc page
    sta page
    bcc !+
    inc page + 1
!:  rts

clear_captions:
    ldx #0
    lda #$20
!:  sta SCREEN_A + PICTURE_CELLS,x
    sta SCREEN_A + 1000 - 256,x
    inx
    bne !-
    rts

raise_picture:
    lda #CURTAIN
    sta text_mode
    jsr wait_frame
    jsr wait_frame
    lda #<picture_bitmap
    sta map
    lda #>picture_bitmap
    sta map + 1
    lda #<PICTURE_BITMAP
    sta scr
    lda #>PICTURE_BITMAP
    sta scr + 1
    ldx #>(PICTURE_CELLS * 8 + 320 + 255)
    ldy #0
!:  lda (map),y
    sta (scr),y
    iny
    bne !-
    inc map + 1
    inc scr + 1
    dex
    bne !-
    jsr clear_captions
    ldx #0
!:  lda picture_colours,x
    sta $d800,x
    lda picture_colours + 256,x
    sta $d900,x
    lda #15
    sta $d800 + 1000 - 256,x
    inx
    bne !-
    ldx #PICTURE_CELLS - 512 - 1
!:  lda picture_colours + 512,x
    sta $da00,x
    dex
    bpl !-
    ldx #39
!:  lda #0
    sta $d800 + PICTURE_CELLS,x
    lda #15
    sta $d800 + PICTURE_CELLS + 40,x
    sta $d800 + PICTURE_CELLS + 80,x
    sta $d800 + PICTURE_CELLS + 120,x
    dex
    bpl !-
    lda #1
    sta picture
    lda #READING
    sta text_mode
    rts

line_low: .fill 25, <(SCREEN_A + i * 40)
line_high: .fill 25, >(SCREEN_A + i * 40)

show_page:
    jsr print_page
!:  jsr wait_frame
    jsr read_input
    lda pad
    and #PAD_FIRE
    bne !-
!:  jsr wait_frame
    jsr read_input
    lda pad
    and #PAD_FIRE
    beq !-
    rts
