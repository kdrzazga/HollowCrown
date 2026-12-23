row_low: .fill MAP_H + 4, <(LIVE + min(i, MAP_H) * MAP_W)
row_high: .fill MAP_H + 4, >(LIVE + min(i, MAP_H) * MAP_W)

reset_level:
    lda #0
    sta map
    sta scr
    sta page
    lda #>PLAIN
    sta map + 1
    lda #>LIVE
    sta scr + 1
    lda #>SCENT
    sta page + 1
    ldx #$15
    ldy #0
!:  lda (map),y
    sta (scr),y
    lda #0
    sta (page),y
    iny
    bne !-
    inc map + 1
    inc scr + 1
    inc page + 1
    dex
    bne !-
    ldx #MAP_W + 3
    lda #T_WATER
!:  sta LIVE + MAP_W * MAP_H,x
    dex
    bpl !-
    ldx #ROOMS - 1
!:  lda #0
    sta revealed,x
    stx room
    lda #0
    jsr paint_room
    ldx room
    dex
    bpl !-
    ldx #ENTITIES - 1
    lda #0
!:  sta attack,x
    sta resting,x
    sta stunned,x
    sta trail,x
    sta wander,x
    sta stride,x
    sta awake,x
    sta angry,x
    sta present,x
    sta health,x
    dex
    bpl !-
    ldx #ENTITIES - 1
    lda #NONE
!:  sta slot,x
    sta target,x
    sta home,x
    dex
    bpl !-
    ldx #SLOTS - 1
!:  sta occupant,x
    dex
    bpl !-
    ldx #ENEMIES - 1
!:  lda start_kind,x
    sta kind,x
    tay
    lda first_health,y
    sta health,x
    lda start_xl,x
    sta ex_low,x
    lda start_xh,x
    sta ex_high,x
    lda start_yl,x
    sta ey_low,x
    lda start_yh,x
    sta ey_high,x
    lda start_room,x
    sta home,x
    lda start_dir,x
    sta facing,x
    dex
    bpl !-
    lda #LADY
    sta kind + WOMAN
    lda #<WOMAN_X
    sta ex_low + WOMAN
    lda #>WOMAN_X
    sta ex_high + WOMAN
    lda #<WOMAN_Y
    sta ey_low + WOMAN
    lda #>WOMAN_Y
    sta ey_high + WOMAN
    lda #KNIGHT
    sta kind + PLAYER
    lda #HERO_HEALTH
    sta health + PLAYER
    lda #<START_X
    sta ex_low + PLAYER
    lda #>START_X
    sta ex_high + PLAYER
    lda #<START_Y
    sta ey_low + PLAYER
    lda #>START_Y
    sta ey_high + PLAYER
    lda #0
    sta facing + PLAYER
    sta strike
    sta game_over
    sta trap_open
    sta cage_open
    sta have_keys
    sta hinted
    sta hurt
    sta message_time
    sta scent_step
    sta tick
    lda #18
    sta rebels_left
    lda #7
    sta dogs_left
    rts

first_health: .byte DOG_HEALTH, REBEL_HEALTH

paint_room:
    sta painting
    ldx room
    lda room_top,x
    sta tile_y
!row:
    ldy tile_y
    jsr point_to_row
    ldx room
    ldy room_left,x
!cell:
    lda painting
    beq !+
    lda (page),y
!:  sta (map),y
    tya
    iny
    cmp room_right,x
    bne !cell-
    lda tile_y
    inc tile_y
    cmp room_bottom,x
    bne !row-
    rts

point_to_row:
    lda row_low,y
    sta map
    sta page
    lda row_high,y
    sta map + 1
    sec
    sbc #(>LIVE) - (>PLAIN)
    sta page + 1
    rts

reveal_room:
    cmp #NONE
    beq !done+
    tax
    lda revealed,x
    bne !done+
    lda #1
    sta revealed,x
    stx room
    jsr paint_room
    jsr stamp_changes
    lda room
    cmp #HOUSE_ROOM
    bcc !done+
    ldx #ENEMIES - 1
!:  lda home,x
    cmp room
    bne !next+
    lda #1
    sta awake,x
    sta angry,x
!next:
    dex
    bpl !-
!done:
    rts

stamp_changes:
    lda trap_open
    beq !+
    lda revealed
    beq !+
    ldx #TRAP_X
    ldy #TRAP_Y
    lda #TRAP_SIZE
    sta temp
    sta temp2
    lda #T_HOLE
    jsr stamp_area
!:  lda cage_open
    beq !+
    lda revealed + 1
    beq !+
    ldx #BARS_X
    ldy #BARS_Y
    lda #1
    sta temp
    lda #BARS_SIZE
    sta temp2
    lda #T_ROOMFLOOR
    jsr stamp_area
!:  lda #1
    sta dirty
    rts

stamp_area:
    sta amount
    stx tile_x
    sty tile_y
!row:
    ldy tile_y
    jsr point_to_row
    ldy tile_x
    ldx temp
    lda amount
!:  sta (map),y
    iny
    dex
    bne !-
    inc tile_y
    dec temp2
    bne !row-
    rts

tile_at:
    lda qx
    lsr
    lsr
    lsr
    lsr
    sta tile_x
    lda qx + 1
    asl
    asl
    asl
    asl
    ora tile_x
    sta tile_x
    lda qy
    lsr
    lsr
    lsr
    lsr
    sta tile_y
    lda qy + 1
    asl
    asl
    asl
    asl
    ora tile_y
    sta tile_y
    tay
    lda row_low,y
    sta map
    lda row_high,y
    sta map + 1
    ldy tile_x
    lda (map),y
    rts

open_door:
    ldx #DOORS - 1
!find:
    lda bump_x
    sec
    sbc door_x,x
    sta temp
    lda bump_y
    sec
    sbc door_y,x
    sta temp2
    ldy door_upright,x
    bne !+
    lda temp2
    bne !next+
    lda temp
    jmp !compare+
!:  lda temp
    bne !next+
    lda temp2
!compare:
    cmp #2
    bcc !found+
!next:
    dex
    bpl !find-
    rts
!found:
    lda door_locked,x
    beq !+
    lda have_keys
    bne !+
    lda #<locked_message
    ldy #>locked_message
    jmp tell
!:  stx other
    lda #1
    sta temp
    sta temp2
    lda door_upright,x
    beq !+
    inc temp2
    bne !stamp+
!:  inc temp
!stamp:
    lda door_y,x
    tay
    lda door_x,x
    tax
    lda #T_DOOR_OPEN
    jsr stamp_area
    ldx other
    lda door_first,x
    jsr reveal_room
    ldx other
    lda door_second,x
    jsr reveal_room
    lda #1
    sta dirty
    lda #SOUND_DOOR
    jmp play_sound

pull_trap:
    lda trap_open
    bne !done+
    inc trap_open
    jsr stamp_changes
    lda #SOUND_CRASH
    jsr play_sound
    lda #<trap_message
    ldy #>trap_message
    jsr tell
    ldx #ENTITIES - 1
!:  lda present,x
    beq !next+
    lda column_of,x
    sec
    sbc #TRAP_X
    cmp #TRAP_SIZE
    bcs !next+
    lda row_of,x
    sec
    sbc #TRAP_Y
    cmp #TRAP_SIZE
    bcs !next+
    cpx #PLAYER
    beq !next+
    stx victim
    jsr kill
    ldx victim
!next:
    dex
    bpl !-
!done:
    rts

pull_cage:
    lda cage_open
    bne !done+
    inc cage_open
    jsr stamp_changes
    lda #SOUND_DOOR
    jsr play_sound
    lda #<cage_message
    ldy #>cage_message
    jsr tell
    ldx #ENEMIES - 1
!:  lda home,x
    cmp #1
    bne !next+
    lda kind,x
    bne !next+
    lda #1
    sta awake,x
!next:
    dex
    bpl !-
!done:
    rts
