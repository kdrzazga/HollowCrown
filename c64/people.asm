step_x: .byte 0, 1, 1, 1, 0, $ff, $ff, $ff
step_y: .byte $ff, $ff, 0, 1, 1, 1, 0, $ff
direction_of: .byte 7, 0, 1, 6, 0, 2, 5, 4, 3

survey:
    ldx #ENTITIES - 1
!:  lda #0
    sta present,x
    lda health,x
    beq !next+
    ldy home,x
    cpy #NONE
    beq !here+
    lda revealed,y
    beq !next+
!here:
    lda #1
    sta present,x
    lda ex_low,x
    sta qx
    lda ex_high,x
    sta qx + 1
    lda ey_low,x
    sta qy
    lda ey_high,x
    sta qy + 1
    jsr tile_at
    lda tile_x
    sta column_of,x
    lda tile_y
    sta row_of,x
!next:
    dex
    bpl !-
    rts

times_speed:
    cmp #0
    beq !zero+
    bmi !minus+
    lda speed
    rts
!minus:
    lda #0
    sec
    sbc speed
!zero:
    rts

aim_step:
    lda sgx
    jsr times_speed
    sta mvx
    lda sgy
    jsr times_speed
    sta mvy
    rts

.macro AddSigned(step, source_low, source_high, result) {
    ldy #0
    lda step
    bpl !+
    dey
!:  clc
    adc source_low,x
    sta result
    tya
    adc source_high,x
    sta result + 1
}

.macro Offset(source, distance, result) {
    clc
    lda source
    adc #<distance
    sta result
    lda source + 1
    adc #>distance
    sta result + 1
}

try_move:
    lda #0
    sta blocked
    sta walked
    lda mvx
    beq !vertical+
    AddSigned(mvx, ex_low, ex_high, nx)
    lda ey_low,x
    sta ny
    lda ey_high,x
    sta ny + 1
    lda mvx
    bmi !left+
    Offset(nx, BODY, qx)
    jmp !+
!left:
    Offset(nx, -BODY, qx)
!:  Offset(ny, -BODY, qy)
    jsr passable
    bcs !stop+
    Offset(ny, BODY, qy)
    jsr passable
    bcs !stop+
    lda nx
    sta ex_low,x
    lda nx + 1
    sta ex_high,x
    inc walked
    jmp !vertical+
!stop:
    inc blocked
!vertical:
    lda mvy
    beq !done+
    AddSigned(mvy, ey_low, ey_high, ny)
    lda ex_low,x
    sta nx
    lda ex_high,x
    sta nx + 1
    lda mvy
    bmi !up+
    Offset(ny, BODY, qy)
    jmp !+
!up:
    Offset(ny, -BODY, qy)
!:  Offset(nx, -BODY, qx)
    jsr passable
    bcs !stop+
    Offset(nx, BODY, qx)
    jsr passable
    bcs !stop+
    lda ny
    sta ey_low,x
    lda ny + 1
    sta ey_high,x
    inc walked
    rts
!stop:
    inc blocked
!done:
    rts

passable:
    jsr tile_at
    cmp #FIRST_SOLID
    bcs !solid+
    cpx #PLAYER
    beq !free+
    cmp #T_HOLE
    beq !solid+
    cmp #T_DARK
    beq !solid+
!free:
    clc
    rts
!solid:
    sta bump_tile
    lda tile_x
    sta bump_x
    lda tile_y
    sta bump_y
    sec
    rts

update_player:
    ldx #PLAYER
    stx me
    lda health,x
    bne !+
    rts
!:  lda strike
    beq !free+
    dec strike
    lda strike
    cmp #STRIKE_MOMENT
    bne !+
    jsr strike_blow
!:  jmp !feel+
!free:
    lda pad
    and #PAD_FIRE
    beq !walk+
    lda old_pad
    and #PAD_FIRE
    bne !walk+
    jsr use_or_strike
    jmp !feel+
!walk:
    lda #0
    sta sgx
    sta sgy
    lda pad
    lsr
    bcc !+
    dec sgy
!:  lsr
    bcc !+
    inc sgy
!:  lsr
    bcc !+
    dec sgx
!:  lsr
    bcc !+
    inc sgx
!:  lda sgx
    ora sgy
    beq !feel+
    lda #HERO_SPEED
    ldy sgx
    beq !+
    ldy sgy
    beq !+
    lda #HERO_SLANT_SPEED
!:  sta speed
    jsr turn_to_signs
    jsr aim_step
    lda #0
    sta bump_tile
    jsr try_move
    inc stride,x
    lda bump_tile
    cmp #T_DOOR_HOUSE
    beq !door+
    cmp #T_DOOR_BIG
    bne !feel+
!door:
    jsr open_door
!feel:
    ldx #PLAYER
    lda ex_low,x
    sta qx
    lda ex_high,x
    sta qx + 1
    lda ey_low,x
    sta qy
    lda ey_high,x
    sta qy + 1
    jsr tile_at
    cmp #T_HOLE
    bne !+
    lda #FELL
    sta game_over
    lda #0
    sta health + PLAYER
    lda #SOUND_CRASH
    jmp play_sound
!:  cmp #T_BREAD
    bcc !scent+
    cmp #T_KEYS + 1
    bcs !scent+
    jsr pick_up
!scent:
    ldy tile_y
    lda row_low,y
    sta map
    lda row_high,y
    clc
    adc #(>SCENT) - (>LIVE)
    sta map + 1
    ldy tile_x
    lda (map),y
    beq !+
    cmp scent_step
    beq !done+
!:  inc scent_step
    bne !+
    inc scent_step
!:  lda scent_step
    sta (map),y
!done:
    rts

pick_up:
    pha
    ldx #T_ROOMFLOOR
    lda tile_x
    cmp #20
    bcc !+
    cmp #40
    bcs !+
    lda tile_y
    cmp #20
    bcc !+
    ldx #T_COBBLE
!:  txa
    ldy tile_x
    sta (map),y
    lda #1
    sta dirty
    sta hud_dirty
    lda #SOUND_TAKE
    jsr play_sound
    pla
    cmp #T_KEYS
    bne !food+
    inc have_keys
    lda #<keys_message
    ldy #>keys_message
    jmp tell
!food:
    sec
    sbc #T_BREAD
    tax
    lda health + PLAYER
    clc
    adc food_value,x
    cmp #HERO_HEALTH
    bcc !+
    lda #HERO_HEALTH
!:  sta health + PLAYER
    rts

food_value: .byte 3, 4, 6

use_or_strike:
    ldy facing + PLAYER
    lda step_x,y
    sta sgx
    lda step_y,y
    sta sgy
    lda #13
    sta speed
    jsr aim_step
    AddSigned(mvx, ex_low, ex_high, qx)
    AddSigned(mvy, ey_low, ey_high, qy)
    jsr tile_at
    cmp #T_LEVER_TRAP
    bne !+
    jmp pull_trap
!:  cmp #T_LEVER_CAGE
    bne !+
    jmp pull_cage
!:  lda #STRIKE_TIME
    sta strike
    lda #SOUND_SWING
    jsr play_sound
    ldy #SLOTS - 1
!:  ldx occupant,y
    bmi !next+
    lda kind,x
    cmp #REBEL
    bne !next+
    lda #1
    sta awake,x
    sta angry,x
!next:
    dey
    bpl !-
    ldx #PLAYER
    rts

strike_blow:
    ldy facing + PLAYER
    lda step_x,y
    sta sgx
    lda step_y,y
    sta sgy
    lda #12
    sta speed
    jsr aim_step
    AddSigned(mvx, ex_low, ex_high, gx)
    AddSigned(mvy, ey_low, ey_high, gy)
    lda #SLOTS - 1
    sta moving
!:  ldy moving
    ldx occupant,y
    bmi !next+
    jsr measure
    lda adx
    cmp #17
    bcs !next+
    lda ady
    cmp #17
    bcs !next+
    jsr cut_down
!next:
    dec moving
    bpl !-
    ldx #PLAYER
    rts

cut_down:
    stx victim
    cpx #WOMAN
    bne !+
    lda #MURDER
    sta game_over
    lda #0
    sta health + WOMAN
    rts
!:  lda #STUN_TIME
    sta stunned,x
    lda #0
    sta attack,x
    lda #SWORD_DAMAGE
    jsr wound
    ldx victim
    lda health,x
    beq !+
    ldy facing + PLAYER
    lda step_x,y
    sta sgx
    lda step_y,y
    sta sgy
    lda #7
    sta speed
    jsr aim_step
    jsr try_move
!:  rts

wound:
    sta amount
    lda #SOUND_HIT
    jsr play_sound
    ldx victim
    cpx #PLAYER
    bne !+
    lda #1
    sta hud_dirty
    lda #4
    sta hurt
!:  lda health,x
    sec
    sbc amount
    beq !dead+
    bcc !dead+
    sta health,x
    rts
!dead:
    cpx #PLAYER
    bne kill
    lda #0
    sta health,x
    lda game_over
    bne !+
    lda #DIED
    sta game_over
!:  rts

kill:
    ldx victim
    lda #0
    sta health,x
    sta present,x
    ldy slot,x
    bmi !+
    lda #NONE
    sta occupant,y
    sta slot,x
!:  lda ex_low,x
    sta qx
    lda ex_high,x
    sta qx + 1
    lda ey_low,x
    sta qy
    lda ey_high,x
    sta qy + 1
    jsr tile_at
    cmp #T_COBBLE
    bcc !+
    cmp #T_ROOMFLOOR + 1
    bcs !+
    lda #T_CORPSE
    sta (map),y
    lda #1
    sta dirty
!:  lda #1
    sta hud_dirty
    lda kind,x
    cmp #REBEL
    beq !rebel+
    dec dogs_left
    rts
!rebel:
    dec rebels_left
    bne hint
    lda #HERO_HEALTH
    sta health + WOMAN
    lda #<victory_message
    ldy #>victory_message
    jmp tell

hint:
    lda hinted
    bne !done+
    ldx #ENEMIES - 1
!:  lda health,x
    beq !next+
    lda kind,x
    beq !next+
    ldy home,x
    bmi !done+
    lda revealed,y
    bne !done+
    cpy #HOUSE_ROOM
    bcc !done+
!next:
    dex
    bpl !-
    inc hinted
    lda #<hint_message
    ldy #>hint_message
    jmp tell
!done:
    rts

goal_is_entity:
    lda ex_low,y
    sta gx
    lda ex_high,y
    sta gx + 1
    lda ey_low,y
    sta gy
    lda ey_high,y
    sta gy + 1
    rts

.macro Measure(goal, source_low, source_high, sign, distance) {
    lda #1
    sta sign
    sec
    lda goal
    sbc source_low,x
    sta temp
    lda goal + 1
    sbc source_high,x
    bpl !+
    dec sign
    dec sign
    sta temp2
    sec
    lda #0
    sbc temp
    sta temp
    lda #0
    sbc temp2
!:  beq !near+
    lda #$ff
    sta temp
!near:
    lda temp
    sta distance
    bne !+
    sta sign
!:
}

measure:
    Measure(gx, ex_low, ex_high, sgx, adx)
    Measure(gy, ey_low, ey_high, sgy, ady)
    rts

face_goal:
    lda adx
    lsr
    cmp ady
    bcc !+
    lda #0
    sta sgy
    beq turn_to_signs
!:  lda ady
    lsr
    cmp adx
    bcc turn_to_signs
    lda #0
    sta sgx
turn_to_signs:
    lda sgy
    clc
    adc #1
    sta temp
    asl
    adc temp
    adc sgx
    clc
    adc #1
    cmp #4
    beq !+
    tay
    lda direction_of,y
    sta facing,x
!:  rts

release_slots:
    ldx #ENTITIES - 2
!:  lda slot,x
    bmi !next+
    jsr on_screen
    bcs !next+
    ldy slot,x
    lda #NONE
    sta occupant,y
    sta slot,x
!next:
    dex
    bpl !-
    rts

on_screen:
    sec
    lda ex_low,x
    sbc cam_x
    sta temp
    lda ex_high,x
    sbc cam_x + 1
    sta temp2
    clc
    lda temp
    adc #12
    sta temp
    lda temp2
    adc #0
    beq !rows+
    cmp #1
    bne !outside+
    lda temp
    cmp #<328
    bcs !outside+
!rows:
    sec
    lda ey_low,x
    sbc cam_y
    sta temp
    lda ey_high,x
    sbc cam_y + 1
    sta temp2
    clc
    lda temp
    adc #10
    sta temp
    lda temp2
    adc #0
    bne !outside+
    lda temp
    cmp #181
    bcs !outside+
    sec
    rts
!outside:
    clc
    rts

claim_slot:
    ldy #SLOTS - 1
!:  lda occupant,y
    bmi !free+
    dey
    bpl !-
    clc
    rts
!free:
    txa
    sta occupant,y
    tya
    sta slot,x
    sec
    rts

update_enemy:
    lda health,x
    bne !+
!gone:
    rts
!:  lda present,x
    beq !gone-
    lda slot,x
    bpl !act+
    jsr on_screen
    bcc !act+
    jsr claim_slot
    bcs !act+
    jmp retreat
!act:
    cpx #WOMAN
    beq !gone-
    lda stunned,x
    beq !+
    dec stunned,x
    rts
!:  lda resting,x
    beq !+
    dec resting,x
!:  txa
    eor tick
    and #7
    bne !+
    jsr think
    ldx me
!:  ldy target,x
    bmi !idle+
    lda health,y
    bne !+
    lda #NONE
    sta target,x
!idle:
    lda #0
    sta attack,x
    rts
!:  jsr goal_is_entity
    jsr measure
    lda attack,x
    beq !+
    jmp continue_attack
!:  lda adx
    cmp #REACH
    bcs !chase+
    lda ady
    cmp #REACH
    bcs !chase+
    jsr face_goal
    lda resting,x
    bne !+
    lda #BITE_TIME
    sta attack,x
!:  rts
!chase:
    lda ex_low,x
    sta old_x
    lda ex_high,x
    sta old_x + 1
    lda ey_low,x
    sta old_y
    lda ey_high,x
    sta old_y + 1
    lda #DOG_SPEED
    ldy kind,x
    beq !+
    lda #REBEL_SPEED
!:  sta speed
    lda trail,x
    beq !direct+
    dec trail,x
    jsr follow_trail
    ldx me
    jmp !step+
!direct:
    jsr settle_signs
!step:
    jsr turn_to_signs
    jsr aim_step
    jsr try_move
    inc stride,x
    jsr keep_apart
    lda walked
    beq !stuck+
    lda blocked
    beq !+
    lda trail,x
    bne !+
!stuck:
    lda #TRAIL_TIME
    sta trail,x
    jsr random
    and #7
    sta wander,x
!:  lda slot,x
    bpl !done+
    jsr on_screen
    bcc !done+
    jsr claim_slot
    bcs !done+
    jsr step_back
!done:
    rts

settle_signs:
    lda speed
    cmp adx
    bcc !+
    lda #0
    sta sgx
!:  lda speed
    cmp ady
    bcc !+
    lda #0
    sta sgy
!:  rts

step_back:
    lda old_x
    sta ex_low,x
    lda old_x + 1
    sta ex_high,x
    lda old_y
    sta ey_low,x
    lda old_y + 1
    sta ey_high,x
    rts

keep_apart:
    lda slot,x
    bmi !done+
    lda #SLOTS - 1
    sta moving
!:  ldy moving
    lda occupant,y
    bmi !next+
    cmp me
    bcs !next+
    tay
    jsr goal_is_entity
    jsr measure
    lda adx
    cmp #12
    bcs !next+
    lda ady
    cmp #12
    bcs !next+
    lda #0
    sta walked
    jmp step_back
!next:
    dec moving
    bpl !-
!done:
    rts

retreat:
    ldy #PLAYER
    jsr goal_is_entity
    jsr measure
    lda #RETREAT_SPEED
    sta speed
    lda #0
    sec
    sbc sgx
    sta sgx
    lda #0
    sec
    sbc sgy
    sta sgy
    lda #0
    sta attack,x
    jsr aim_step
    jmp try_move

continue_attack:
    dec attack,x
    lda attack,x
    bne !+
    lda #REST_TIME
    sta resting,x
    rts
!:  cmp #BITE_MOMENT
    bne !done+
    lda adx
    cmp #HIT_REACH
    bcs !done+
    lda ady
    cmp #HIT_REACH
    bcs !done+
    lda slot,x
    bmi !done+
    lda target,x
    sta victim
    cmp #PLAYER
    beq !hero+
    tay
    lda #1
    sta awake,y
    lda #BRAWL_DAMAGE
    jmp wound
!hero:
    jsr random
    and #7
    clc
    adc #6
    ldy kind,x
    bne !+
    sbc #1
!:  jmp wound
!done:
    rts

think:
    lda #NONE
    sta best
    sta chosen
    lda kind,x
    beq !dog+
    lda angry,x
    beq !+
    ldy #PLAYER
    jsr consider
!:  ldy #ENEMIES - 1
!next:
    lda present,y
    beq !+
    lda awake,y
    beq !+
    lda kind,y
    bne !+
    lda #10
    cmp best
    bcs !limit+
    sta best
!limit:
    jsr consider
!:  dey
    bpl !next-
    jmp !decide+
!dog:
    lda awake,x
    beq !decide+
    ldy #PLAYER
    jsr consider
    ldy #ENEMIES - 1
!next:
    lda present,y
    beq !+
    lda kind,y
    beq !+
    jsr consider
!:  dey
    bpl !next-
!decide:
    lda chosen
    sta target,x
    rts

consider:
    lda column_of,x
    sec
    sbc column_of,y
    bcs !+
    eor #$ff
    adc #1
!:  sta temp
    lda row_of,x
    sec
    sbc row_of,y
    bcs !+
    eor #$ff
    adc #1
!:  clc
    adc temp
    cmp best
    bcs !+
    sta best
    sty chosen
!:  rts

follow_trail:
    lda target,x
    cmp #PLAYER
    bne !wander+
    ldy row_of,x
    lda column_of,x
    jsr scent_age
    sta best
    sta own_age
    lda #NONE
    sta chosen
    lda #7
    sta moving
!:  ldx me
    ldy moving
    lda column_of,x
    clc
    adc step_x,y
    pha
    lda row_of,x
    clc
    adc step_y,y
    tay
    pla
    jsr scent_age
    cmp best
    bcs !next+
    sta best
    lda moving
    sta chosen
!next:
    dec moving
    bpl !-
    ldx me
    ldy chosen
    bpl !found+
    lda own_age
    cmp #NONE
    beq !wander+
    ldy #PLAYER
    jsr goal_is_entity
    jsr measure
    jmp settle_signs
!found:
    lda column_of,x
    clc
    adc step_x,y
    jsr tile_middle
    sta gx
    lda temp2
    sta gx + 1
    lda row_of,x
    clc
    adc step_y,y
    jsr tile_middle
    sta gy
    lda temp2
    sta gy + 1
    jsr measure
    jmp settle_signs
!wander:
    ldy wander,x
    lda step_x,y
    sta sgx
    lda step_y,y
    sta sgy
    rts

tile_middle:
    pha
    lsr
    lsr
    lsr
    lsr
    sta temp2
    pla
    asl
    asl
    asl
    asl
    ora #8
    rts

scent_age:
    sta tile_x
    lda row_low,y
    sta map
    lda row_high,y
    clc
    adc #(>SCENT) - (>LIVE)
    sta map + 1
    ldy tile_x
    lda (map),y
    beq !never+
    sta temp
    lda scent_step
    sec
    sbc temp
    cmp #NONE
    bne !+
    lda #NONE - 1
!:  rts
!never:
    lda #NONE
    rts

meet_woman:
    lda health + WOMAN
    beq !done+
    lda slot + WOMAN
    bmi !done+
    lda health + PLAYER
    beq !done+
    ldx #WOMAN
    ldy #PLAYER
    jsr goal_is_entity
    jsr measure
    jsr face_goal
    lda adx
    cmp #26
    bcs !done+
    lda ady
    cmp #26
    bcs !done+
    lda game_over
    bne !done+
    lda #TALK
    sta game_over
!done:
    rts
