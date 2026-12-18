; =====================================================================
;  HOEHLENRETTER - Level 1   (ZX Spectrum Next, Layer 2 + Hardware-Sprites)
;  Eine Hommage an H.E.R.O. - eigener Level-Aufbau und eigene Grafik.
; =====================================================================
CMAP     equ 0xE000          ; Kollisionskarte 64x48 (4x4-Pixel-Kacheln)
ST_TITLE equ 0
ST_PLAY  equ 1
ST_DEAD  equ 2
ST_WIN   equ 3
SPMIN    equ 22
SPMAX    equ 150
STARTX   equ 40
STARTY   equ 66
L2PAGE0  equ 18              ; Layer-2 = 16K-Banks 9,10,11 = 8K-Pages 18..23
PALBASE  equ 0x5B00          ; Licht-Paletten in Bank 5
PALSIZE  equ NUMCOL*2
HEROSLOT equ 10

         org 0x8000
start:
         di
         ld sp,0xFDF0
         ld a,0x07               ; CPU auf 28 MHz
         ld e,3
         call nreg
         ; ---- IM2-Vektortabelle (robust gegen Datenbus-Wert) ----
         ld hl,0xFE00
         ld de,0xFE01
         ld bc,256
         ld (hl),0xFD
         ldir
         ld hl,0xFDFD
         ld (hl),0xFB            ; ei
         inc hl
         ld (hl),0xED            ; reti
         inc hl
         ld (hl),0x4D
         ld a,0xFE
         ld i,a
         im 2
         ; ---- Layer 2, Transparenz, Layer-Reihenfolge U-S-L, Sprites an ----
         ld a,0x12
         ld e,9
         call nreg
         ld a,0x14
         ld e,0xE3
         call nreg
         ld a,0x4B
         ld e,0xE3
         call nreg
         ld a,0x15
         ld e,0x11
         call nreg
         ; ---- Layer-2-Palette (9 Bit) ----
         ld a,5
         call loadpal
         ; ---- ULA-Papier schwarz -> transparent (Text liegt über allem) ----
         ld a,0x43
         ld e,0x00
         call nreg
         ld a,0x40
         ld e,16
         call nreg
         ld a,0x41
         ld e,0xE3
         call nreg
         ld a,0x40
         ld e,24
         call nreg
         ld a,0x41
         ld e,0xE3
         call nreg
         ; ---- Sprite-Muster hochladen ----
         ld bc,0x303B
         xor a
         out (c),a
         ld hl,sprdata
         ld d,NUMPAT
.spr:    ld bc,0x005B
         otir
         dec d
         jr nz,.spr
         ; ---- alle 128 Sprites aus ----
         ld bc,0x303B
         xor a
         out (c),a
         ld d,128
.hide:   xor a
         out (0x57),a
         out (0x57),a
         out (0x57),a
         ld a,0x40
         out (0x57),a
         xor a
         out (0x57),a
         dec d
         jr nz,.hide
         ; ---- Layer 2 einschalten, Rahmen schwarz ----
         ld bc,0x123B
         ld a,2
         out (c),a
         xor a
         out (0xFE),a
         call clearula
         call soundinit
         ei
         ; ---- Titelbild ----
gotitle:
         call resetlevel
         call clearula
         ld hl,txt_title
         call printlist
         ld a,ST_TITLE
         ld (state),a

; =====================================================================
mainloop:
         halt
         call drawsprites
         call selpal
         call music
         call sfx
         call readkeys
         ld hl,frame
         inc (hl)
         ld a,(state)
         cp ST_TITLE
         jp z,dotitle
         cp ST_PLAY
         jp z,doplay
         cp ST_DEAD
         jp z,dodead
         jp dowin

dotitle:
         ld a,(press)
         and 0x10
         jp z,mainloop
         call clearula
         ld a,ST_PLAY
         ld (state),a
         jp mainloop

dodead:
         call updexpl
         ld hl,timer
         dec (hl)
         jp nz,mainloop
         call resetlevel
         call clearula
         ld a,ST_PLAY
         ld (state),a
         jp mainloop

dowin:
         call updexpl
         ld a,(press)
         and 0x10
         jp z,mainloop
         call resetlevel
         call clearula
         ld a,ST_PLAY
         ld (state),a
         jp mainloop

; =====================================================================
doplay:
         call moveh
         ld a,(frame)
         and 1
         call nz,moveh           ; 1,5 Pixel pro Frame
         call movev
         call spider
         call dolaser
         call lampchk
         call dodyn
         call updexpl
         ld a,(lampoff)
         or a
         call nz,drawdark
         ld a,(state)
         cp ST_PLAY
         jp nz,mainloop
         ; ---- Lava? ----
         ld a,(hx)
         add a,8
         ld d,a
         ld a,(hy+1)
         add a,15
         ld e,a
         call tileat
         cp 2
         jr nz,.nolava
         call die
         jp mainloop
.nolava:
         ld a,(hy+1)
         cp 178
         jr c,.inside
         call die
         jp mainloop
.inside:
         ; ---- Bergmann erreicht? ----
         ld a,(hx)
         sub MX
         jr nc,.p1
         neg
.p1:     cp 12
         jp nc,mainloop
         ld a,(hy+1)
         sub MY
         jr nc,.p2
         neg
.p2:     cp 14
         jp nc,mainloop
         ld a,ST_WIN
         ld (state),a
         xor a
         ld (laser),a
         ld (wint),a
         ld hl,txt_win
         call printlist
         jp mainloop

; ---------------------------------------------------------------------
; horizontale Bewegung (1 Pixel)
moveh:
         ld a,(keys)
         bit 0,a
         jr z,.noright
         xor a
         ld (face),a
         ld a,(hx)
         inc a
         ld b,a
         ld a,(hy+1)
         ld c,a
         call collide
         jr nz,.noright
         ld a,b
         ld (hx),a
.noright:
         ld a,(keys)
         bit 1,a
         ret z
         ld a,1
         ld (face),a
         ld a,(hx)
         dec a
         ld b,a
         ld a,(hy+1)
         ld c,a
         call collide
         ret nz
         ld a,b
         ld (hx),a
         ret

; ---------------------------------------------------------------------
; vertikale Bewegung: Jetpack-Schub gegen Schwerkraft (8.8 Festkomma)
movev:
         ld a,(keys)
         bit 3,a
         jr z,.grav
         ld hl,(vy)
         ld de,-24
         add hl,de
         ld a,h
         cp 0xFE
         jr nz,.vset
         ld a,l
         cp 0x80
         jr nc,.vset
         ld hl,0xFE80            ; max. Steiggeschwindigkeit -1,5 px
         jr .vset
.grav:   ld hl,(vy)
         ld de,20
         add hl,de
         ld a,h
         cp 2
         jr nz,.vset
         ld hl,0x0200            ; max. Fallgeschwindigkeit 2 px
.vset:   ld (vy),hl
         ld hl,(hy)
         ld de,(vy)
         add hl,de
         ld (newy),hl
         ld a,(hy+1)
         ld c,a
         ld a,h
         cp c
         jr nz,.move
         ld a,l
         ld (hy),a
         jr .ground
.move:   ld a,(vy+1)
         bit 7,a
         jr nz,.up
.down:   inc c
         ld a,(hx)
         ld b,a
         call collide
         jr nz,.block
         ld a,c
         ld (hy+1),a
         ld a,(newy+1)
         cp c
         jr nz,.down
         ld a,(newy)
         ld (hy),a
         jr .ground
.up:     dec c
         ld a,(hx)
         ld b,a
         call collide
         jr nz,.block
         ld a,c
         ld (hy+1),a
         ld a,(newy+1)
         cp c
         jr nz,.up
         ld a,(newy)
         ld (hy),a
         jr .ground
.block:  xor a
         ld (hy),a
         ld hl,0
         ld (vy),hl
.ground: ld a,(hx)
         ld b,a
         ld a,(hy+1)
         inc a
         ld c,a
         call collide
         ld a,0
         jr z,.g0
         ld a,1
.g0:     ld (grounded),a
         ret

; ---------------------------------------------------------------------
spider:
         ld a,(spalive)
         or a
         ret z
         ld a,(frame)
         and 1
         jr z,.hit
         ld a,(spy)
         ld b,a
         ld a,(spdir)
         add a,b
         ld (spy),a
         cp SPMIN
         jr nz,.s1
         ld a,1
         ld (spdir),a
.s1:     ld a,(spy)
         cp SPMAX
         jr nz,.hit
         ld a,0xFF
         ld (spdir),a
.hit:    ld a,(hx)
         sub SPX
         jr nc,.h1
         neg
.h1:     cp 11
         ret nc
         ld a,(spy)
         ld b,a
         ld a,(hy+1)
         sub b
         jr nc,.h2
         neg
.h2:     cp 12
         ret nc
         jp die

; ---------------------------------------------------------------------
dolaser:
         ld a,(keys)
         and 0x10
         ld (laser),a
         ret z
         ld a,(spalive)
         or a
         ret z
         ld a,(hy+1)
         ld b,a
         ld a,(spy)
         inc a
         sub b
         jr nc,.l1
         neg
.l1:     cp 10
         ret nc
         ld a,(face)
         or a
         jr nz,.left
         ld a,(hx)
         ld b,a
         ld a,SPX
         sub b
         ret c
         cp 52
         ret nc
         jr .kill
.left:   ld a,SPX
         ld b,a
         ld a,(hx)
         sub b
         ret c
         cp 52
         ret nc
.kill:   xor a
         ld (spalive),a
         ld a,SPX
         ld (explx),a
         ld a,(spy)
         ld (exply),a
         ld a,25
         ld (explt),a
         ret

; ---------------------------------------------------------------------
dodyn:
         ld a,(keys)
         bit 2,a
         jr z,.nodrop
         ld a,(dynt)
         or a
         jr nz,.nodrop
         ld a,(grounded)
         or a
         jr z,.nodrop
         ld a,(hx)
         ld (dynx),a
         ld a,(hy+1)
         ld (dyny),a
         ld a,90
         ld (dynt),a
.nodrop: ld a,(dynt)
         or a
         ret z
         dec a
         ld (dynt),a
         ret nz
         ; ---- Explosion ----
         ld a,(dynx)
         ld (explx),a
         ld a,(dyny)
         ld (exply),a
         ld a,25
         ld (explt),a
         ld a,(wallok)
         or a
         jr z,.nowall
         ld a,(dyny)
         cp 96
         jr c,.nowall
         ld a,(dynx)
         add a,8
         sub WALLX+12
         jr nc,.w1
         neg
.w1:     cp 32
         jr nc,.nowall
         call destroywall
.nowall: ld a,(dynx)
         ld b,a
         ld a,(hx)
         sub b
         jr nc,.d1
         neg
.d1:     cp 26
         ret nc
         ld a,(dyny)
         ld b,a
         ld a,(hy+1)
         sub b
         jr nc,.d2
         neg
.d2:     cp 20
         ret nc
         jp die

; ---------------------------------------------------------------------
updexpl:
         ld a,(explt)
         or a
         jr z,.b0
         dec a
         ld (explt),a
         and 2
         jr z,.c1
         ld a,2
         jr .out
.c1:     ld a,6
         jr .out
.b0:     xor a
.out:    out (0xFE),a
         ret

; ---------------------------------------------------------------------
die:
         ld a,ST_DEAD
         ld (state),a
         ld a,70
         ld (timer),a
         xor a
         ld (laser),a
         ld (dynt),a
         ld a,(hx)
         ld (explx),a
         ld a,(hy+1)
         ld (exply),a
         ld a,25
         ld (explt),a
         ld hl,txt_dead
         jp printlist

; ---------------------------------------------------------------------
resetlevel:
         ld a,STARTX
         ld (hx),a
         ld hl,STARTY*256
         ld (hy),hl
         ld hl,0
         ld (vy),hl
         xor a
         ld (face),a
         ld (dynt),a
         ld (explt),a
         ld (laser),a
         out (0xFE),a
         ld a,1
         ld (spalive),a
         ld (spdir),a
         ld a,60
         ld (spy),a
         ld a,(lampoff)
         or a
         jr z,.l1
         xor a
         ld (lampoff),a
         ld hl,patch_lan
         call blitlan
         call clearula
.l1:     ld a,(wallok)
         or a
         ret nz
         ; Mauer wiederherstellen
         ld hl,patch_wall
         call blitwall
         ld a,1
         call setwalltiles
         ld a,1
         ld (wallok),a
         ret

destroywall:
         ld hl,patch_nowall
         call blitwall
         xor a
         call setwalltiles
         xor a
         ld (wallok),a
         ret

; HL = Quelle -> Layer 2, Rechteck (bl_x, bl_y0..bl_y1-1, Breite bl_w)
blit:
         ld a,(bl_y0)
         ld (prow),a
.row:    ld a,(prow)
         rlca
         rlca
         rlca
         and 7
         add a,L2PAGE0
         push hl
         ld e,a
         ld a,0x56               ; MMU Slot 6 (0xC000) -> Layer-2-Page
         call nreg
         ld a,(prow)
         and 31
         or 0xC0
         ld d,a
         ld a,(bl_x)
         ld e,a
         pop hl
         ld a,(bl_w)
         ld c,a
         ld b,0
         ldir
         ld a,(bl_y1)
         ld b,a
         ld a,(prow)
         inc a
         ld (prow),a
         cp b
         jr nz,.row
         ld a,0x56
         ld e,0
         jp nreg

blitwall:
         ld a,WALLX
         ld (bl_x),a
         ld a,WALLY0
         ld (bl_y0),a
         ld a,WALLY1
         ld (bl_y1),a
         ld a,WALLW
         ld (bl_w),a
         jp blit

blitlan:
         ld a,LANX
         ld (bl_x),a
         ld a,LANY0
         ld (bl_y0),a
         ld a,LANY1
         ld (bl_y1),a
         ld a,LANW
         ld (bl_w),a
         jp blit

; A = Kachelwert für die Mauer
setwalltiles:
         ld hl,CMAP+WT_R0*64+WT_C0
         ld c,WT_H
.r:      push hl
         ld b,WT_W
.cl:     ld (hl),a
         inc hl
         djnz .cl
         pop hl
         ld de,64
         add hl,de
         dec c
         jr nz,.r
         ret

; ---------------------------------------------------------------------
; Kollision: B=x, C=y (Sprite-Ecke) -> NZ wenn fester Fels
collide:
         ld a,c
         inc a
         ld e,a
         call rowchk
         ret nz
         ld a,c
         add a,8
         ld e,a
         call rowchk
         ret nz
         ld a,c
         add a,15
         ld e,a
rowchk:
         ld a,b
         add a,3
         ld d,a
         call tileat
         cp 1
         jr z,.solid
         ld a,b
         add a,12
         ld d,a
         call tileat
         cp 1
         jr z,.solid
         xor a
         ret
.solid:  or a
         ret

; D=px, E=py -> A = Kachelwert
tileat:
         ld a,e
         and 0xFC
         ld l,a
         ld h,0
         add hl,hl
         add hl,hl
         add hl,hl
         add hl,hl
         ld a,d
         srl a
         srl a
         add a,l
         ld l,a
         ld a,h
         adc a,0xE0
         ld h,a
         ld a,(hl)
         ret

; ---------------------------------------------------------------------
readkeys:
         ld e,0
         ld bc,0xDFFE
         in a,(c)
         bit 0,a
         jr nz,.k1
         set 0,e                 ; P = rechts
.k1:     bit 1,a
         jr nz,.k2
         set 1,e                 ; O = links
.k2:     ld bc,0xFDFE
         in a,(c)
         bit 0,a
         jr nz,.k3
         set 2,e                 ; A = Dynamit
.k3:     ld bc,0xFBFE
         in a,(c)
         bit 0,a
         jr nz,.k4
         set 3,e                 ; Q = Schub
.k4:     ld bc,0x7FFE
         in a,(c)
         bit 0,a
         jr nz,.k5
         set 4,e                 ; Leertaste = Laser
.k5:     xor a
         in a,(0x1F)             ; Kempston-Joystick
         cp 0xFF
         jr z,.k6
         and 0x1F
         or e
         ld e,a
.k6:     ld a,(keys)
         cpl
         and e
         ld (press),a
         ld a,e
         ld (keys),a
         ret

; ---------------------------------------------------------------------
; Sprite setzen: A=Slot, HL=X (+32), E=Y (+32), D=Byte3, C=Spiegel-Flags, B=Byte4
setspr:
         push bc
         ld bc,0x303B
         out (c),a
         pop bc
         ld a,l
         out (0x57),a
         ld a,e
         out (0x57),a
         ld a,h
         and 1
         or c
         out (0x57),a
         ld a,d
         out (0x57),a
         ld a,b
         out (0x57),a
         ret

hidespr:                         ; A = Slot
         ld d,0x40
         ld bc,0
         ld hl,0
         ld e,0
         jp setspr

drawsprites:
         ; ---- Held (Slot 0) ----
         ld a,(state)
         cp ST_DEAD
         jr nz,.hero
         ld a,HEROSLOT
         call hidespr
         ld a,7
         call hidespr
         jr .spider
.hero:   ld a,(hx)
         ld l,a
         ld h,0
         ld de,32
         add hl,de
         ld a,(hy+1)
         add a,32
         ld e,a
         ld a,(keys)
         and 8
         ld a,0xC0
         jr z,.f0
         ld a,0xC1
.f0:     ld d,a
         ld a,(face)
         or a
         ld c,0
         jr z,.f1
         ld c,8
.f1:     ld b,0
         ld a,HEROSLOT
         call setspr
         call shadow
         ; ---- Spinne (Slot 1) ----
.spider: ld a,(spalive)
         or a
         jr nz,.sp1
         ld a,1
         call hidespr
         jr .miner
.sp1:    ld hl,SPX+32
         ld a,(spy)
         add a,32
         ld e,a
         ld a,(frame)
         and 8
         ld a,0xC2
         jr z,.sp2
         ld a,0xC3
.sp2:    ld d,a
         ld bc,0
         ld a,1
         call setspr
         ; ---- Bergmann (Slot 2) ----
.miner:  ld hl,MX+32
         ld e,MY+32
         ld a,(frame)
         and 16
         ld a,0xC4
         jr z,.m1
         ld a,0xC5
.m1:     ld d,a
         ld bc,0
         ld a,2
         call setspr
         ; ---- Laser (Slots 3,4) ----
         ld a,(laser)
         or a
         jr nz,.las
         ld a,3
         call hidespr
         ld a,4
         call hidespr
         jr .dyn
.las:    ld a,(hx)
         ld l,a
         ld h,0
         ld a,(face)
         or a
         jr nz,.lleft
         ld de,32+14
         add hl,de
         push hl
         ld de,16
         add hl,de
         jr .lset
.lleft:  ld de,32-14
         add hl,de
         push hl
         ld de,-16
         add hl,de
.lset:   ld a,(hy+1)
         add a,32
         ld e,a
         push de
         ld d,0xC6
         ld bc,0
         ld a,4
         call setspr
         pop de
         pop hl
         ld d,0xC6
         ld bc,0
         ld a,3
         call setspr
         ; ---- Dynamit (Slot 5) ----
.dyn:    ld a,(dynt)
         or a
         jr nz,.dy1
         ld a,5
         call hidespr
         jr .expl
.dy1:    ld a,(dynx)
         ld l,a
         ld h,0
         ld de,32
         add hl,de
         ld a,(dyny)
         add a,32
         ld e,a
         ld a,(frame)
         and 4
         ld a,0xC7
         jr z,.dy2
         ld a,0xC8
.dy2:    ld d,a
         ld bc,0
         ld a,5
         call setspr
         ; ---- Explosion (Slot 6, doppelt groß) ----
.expl:   ld a,(explt)
         or a
         jr nz,.ex1
         ld a,6
         jp hidespr
.ex1:    ld a,(explx)
         ld l,a
         ld h,0
         ld de,32-8
         add hl,de
         ld a,(exply)
         add a,32-8
         ld e,a
         ld a,(explt)
         and 4
         ld a,0xC9
         jr z,.ex2
         ld a,0xCA
.ex2:    ld d,a
         ld b,0x0A
         ld c,0
         ld a,6
         jp setspr

; ---------------------------------------------------------------------
; NextReg schreiben: A=Register, E=Wert
nreg:
         ld bc,0x243B
         out (c),a
         ld b,0x25
         out (c),e
         ret

clearula:
         ld hl,0x4000
         ld de,0x4001
         ld bc,6143
         ld (hl),0
         ldir
         ld hl,0x5800
         ld de,0x5801
         ld bc,767
         ld (hl),0x47
         ldir
         ret

; Textliste: [Zeile, Spalte, Attribut, "TEXT", 0]* , 0xFF
printlist:
         ld a,(hl)
         cp 0xFF
         ret z
         ld (prow),a
         inc hl
         ld a,(hl)
         ld (pcol),a
         inc hl
         ld a,(hl)
         ld (pattr),a
         inc hl
.lp:     ld a,(hl)
         inc hl
         or a
         jr z,printlist
         push hl
         sub 32
         ld l,a
         ld h,0
         add hl,hl
         add hl,hl
         add hl,hl
         ld de,font
         add hl,de
         ld a,(prow)
         and 0x18
         or 0x40
         ld d,a
         ld a,(prow)
         and 7
         rrca
         rrca
         rrca
         ld e,a
         ld a,(pcol)
         or e
         ld e,a
         ld b,8
.gl:     ld a,(hl)
         ld (de),a
         inc hl
         inc d
         djnz .gl
         ld a,(prow)
         ld l,a
         ld h,0
         add hl,hl
         add hl,hl
         add hl,hl
         add hl,hl
         add hl,hl
         ld a,(pcol)
         ld e,a
         ld d,0x58
         add hl,de
         ld a,(pattr)
         ld (hl),a
         ld a,(pcol)
         inc a
         ld (pcol),a
         pop hl
         jr .lp

; =====================================================================
;  LICHT & SCHATTEN
; =====================================================================
; A = Palettennummer -> komplette Layer-2-Palette laden
loadpal:
         ld (curpal),a
         ld hl,PALBASE
         ld de,PALSIZE
         or a
         jr z,.go
         ld b,a
.m:      add hl,de
         djnz .m
.go:     ld a,0x43
         ld e,0x10
         call nreg
         ld a,0x40
         ld e,0
         call nreg
         ld d,NUMCOL
.lp:     ld a,0x44
         ld e,(hl)
         call nreg
         inc hl
         ld a,0x44
         ld e,(hl)
         call nreg
         inc hl
         dec d
         jr nz,.lp
         ret

; Palette passend zum Lichtzustand wählen (Flackern, Lava, Blitz, Dunkel)
selpal:
         ld a,(frame)
         rrca
         rrca
         rrca
         and 3
         ld c,a
         ld a,(lampoff)
         or a
         jr z,.lit
         ld a,c
         add a,17
         jr .set
.lit:    ld a,(explt)
         cp 19
         jr c,.nofl
         ld a,16
         jr .set
.nofl:   ld a,(frame)
         rrca
         rrca
         and 15
         ld l,a
         ld h,0
         ld de,flicktab
         add hl,de
         ld a,(hl)
         add a,a
         add a,a
         add a,c
.set:    ld b,a
         ld a,(curpal)
         cp b
         ret z
         ld a,b
         jp loadpal

flicktab: db 1,2,1,3,2,1,2,2,0,1,2,3,3,2,1,2

; Laterne getroffen oder berührt? -> Licht aus
lampchk:
         ld a,(lampoff)
         or a
         ret nz
         ld a,(hx)
         add a,8
         sub 100
         jr nc,.a1
         neg
.a1:     cp 9
         jr nc,.laser
         ld a,(hy+1)
         add a,8
         sub 32
         jr nc,.a2
         neg
.a2:     cp 13
         jr c,.off
.laser:  ld a,(laser)
         or a
         ret z
         ld a,(hy+1)
         add a,8
         sub 32
         jr nc,.a3
         neg
.a3:     cp 7
         ret nc
         ld a,(face)
         or a
         jr nz,.lf
         ld a,(hx)
         ld b,a
         ld a,96
         sub b
         ret c
         cp 50
         ret nc
         jr .off
.lf:     ld a,(hx)
         sub 92
         ret c
         cp 50
         ret nc
.off:    ld a,1
         ld (lampoff),a
         ld hl,patch_nolan
         call blitlan
         ld a,92
         ld (explx),a
         ld a,24
         ld (exply),a
         ld a,12
         ld (explt),a
         ld hl,0x4000
         ld de,0x4001
         ld bc,6143
         ld (hl),0xFF
         ldir
         ld hl,0x5800
         ld de,0x5801
         ld bc,767
         ld (hl),0x00
         ldir
         xor a
         ld (dkc0),a
         ld (dky0),a
         ret

; A = Pixelzeile -> DE = ULA-Adresse der Zeile (Spalte 0); benutzt B
ularow:
         ld b,a
         and 0x38
         rlca
         rlca
         ld e,a
         ld a,b
         and 0xC0
         rrca
         rrca
         rrca
         ld d,a
         ld a,b
         and 7
         or d
         or 0x40
         ld d,a
         ret

; Dunkelheit mit Lichtkegel um den Helden (ULA-Ebene liegt über allem)
drawdark:
         ld a,(dky0)
         ld (drow),a
         ld a,72
         ld (dcnt),a
.r1:     ld a,(drow)
         call ularow
         ld a,(dkc0)
         add a,e
         ld e,a
         ld a,0xFF
         ld b,10
.f1:     ld (de),a
         inc e
         djnz .f1
         ld hl,drow
         inc (hl)
         ld hl,dcnt
         dec (hl)
         jr nz,.r1
         ; Lava glüht durch die Dunkelheit
         ld a,164
         ld (drow),a
.r2:     ld a,(drow)
         call ularow
         ld a,e
         add a,11
         ld e,a
         ld a,(drow)
         and 1
         ld a,0xAA
         jr z,.d1
         ld a,0x55
.d1:     ld h,a
         ld c,a
         ld a,(drow)
         cp 172
         jr c,.p
         ld c,0
.p:      ld a,(de)
         and h
         ld (de),a
         inc e
         ld b,4
.f2:     ld a,(de)
         and c
         ld (de),a
         inc e
         djnz .f2
         ld a,(de)
         and h
         ld (de),a
         ld hl,drow
         inc (hl)
         ld a,(hl)
         cp 192
         jr nz,.r2
         ; Lichtkegel um den Helden
         ld a,(hx)
         add a,8
         cp 36
         jr nc,.x1
         ld a,36
.x1:     cp 220
         jr c,.x2
         ld a,219
.x2:     sub 36
         ld c,a
         srl a
         srl a
         srl a
         ld (dkc0),a
         ld a,c
         and 6
         ld l,a
         ld h,0
         ld de,masktab
         add hl,de
         ld e,(hl)
         inc hl
         ld d,(hl)
         ld (dmask),de
         ld a,(hy+1)
         add a,8
         cp 36
         jr nc,.y1
         ld a,36
.y1:     cp 156
         jr c,.y2
         ld a,155
.y2:     sub 36
         ld (dky0),a
         ld (drow),a
         ld a,72
         ld (dcnt),a
         ld hl,(dmask)
.r3:     ld a,(drow)
         call ularow
         ld a,(dkc0)
         add a,e
         ld e,a
         ld b,10
.f3:     ld a,(de)
         and (hl)
         ld (de),a
         inc hl
         inc e
         djnz .f3
         ld a,(drow)
         inc a
         ld (drow),a
         ld a,(dcnt)
         dec a
         ld (dcnt),a
         jr nz,.r3
         ret

masktab: dw masks, masks+720, masks+1440, masks+2160

; Schatten des Helden auf dem Boden darunter (Sprite-Slot 7)
shadow:
         ld a,(hx)
         add a,8
         ld d,a
         ld a,(hy+1)
         add a,16
         ld e,a
         ld c,0
.sc:     ld a,e
         cp 188
         jr nc,.hide
         call tileat
         cp 1
         jr z,.found
         cp 2
         jr z,.hide
         ld a,e
         add a,4
         ld e,a
         ld a,c
         add a,4
         ld c,a
         cp 64
         jr c,.sc
.hide:   ld a,7
         jp hidespr
.found:  ld a,e
         and 0xFC
         add a,30
         ld e,a
         ld a,c
         cp 16
         ld a,0xCB
         jr c,.big
         ld a,0xCC
.big:    ld d,a
         ld a,(hx)
         ld l,a
         ld h,0
         ld bc,32
         add hl,bc
         ld bc,0
         ld a,7
         jp setspr

; =====================================================================
;  SOUND: AY-Chip 1 - Kanal A = Melodie, B = Bass, C = Geräusche
; =====================================================================
ayw:                             ; A = Register, E = Wert
         ld bc,0xFFFD
         out (c),a
         ld b,0xBF
         out (c),e
         ret

soundinit:
         ld bc,0xFFFD
         ld a,0xFF               ; AY #1 wählen (TurboSound), Stereo L+R
         out (c),a
         ld d,0
.clr:    ld a,d
         ld e,0
         call ayw
         inc d
         ld a,d
         cp 13
         jr nz,.clr
         ld a,7
         ld e,0x3C
         jp ayw

noteper:                         ; A = Notenindex -> DE = Periode
         add a,a
         ld l,a
         ld h,0
         ld de,notetab
         add hl,de
         ld e,(hl)
         inc hl
         ld d,(hl)
         ret

music:
         ld a,(mtick)
         or a
         jr nz,.decay
         ld a,(mstep)
         ld l,a
         ld h,0
         ld de,mel
         add hl,de
         ld a,(hl)
         or a
         jr z,.nomel
         call noteper
         ld a,0
         call ayw
         ld e,d
         ld a,1
         call ayw
         ld a,12
         ld (mvola),a
.nomel:  ld a,(mstep)
         ld l,a
         ld h,0
         ld de,bas
         add hl,de
         ld a,(hl)
         or a
         jr z,.nobas
         call noteper
         ld a,2
         call ayw
         ld e,d
         ld a,3
         call ayw
         ld a,11
         ld (mvolb),a
.nobas:  ld a,(mstep)
         inc a
         and 127
         ld (mstep),a
.decay:  ld a,(mtick)
         inc a
         cp 8
         jr c,.t1
         xor a
.t1:     ld (mtick),a
         ld a,(frame)
         and 1
         jr nz,.vol
         ld a,(mvola)
         cp 4
         jr c,.v1
         dec a
         ld (mvola),a
.v1:     ld a,(mvolb)
         cp 6
         jr c,.vol
         dec a
         ld (mvolb),a
.vol:    ld a,(mvola)
         ld e,a
         ld a,8
         call ayw
         ld a,(mvolb)
         ld e,a
         ld a,9
         jp ayw

sfx:
         ld a,(state)
         cp ST_DEAD
         jr nz,.nd
         ; ---- Tod: abfallender Ton (+ Explosion) ----
         ld a,(timer)
         ld l,a
         ld h,0
         add hl,hl
         add hl,hl
         add hl,hl
         ex de,hl
         ld hl,900
         or a
         sbc hl,de
         call tonec
         ld a,(timer)
         srl a
         srl a
         call volc
         ld a,24
         call noise
         ld e,0x18
         ld a,(explt)
         or a
         jr nz,.mx
         ld e,0x38
.mx:     ld a,7
         jp ayw
.nd:     ld a,(explt)
         or a
         jr z,.nx
         ; ---- Explosion: Rauschen, abklingend ----
         srl a
         add a,3
         call volc
         ld a,(explt)
         srl a
         ld b,a
         ld a,31
         sub b
         call noise
         ld e,0x1C
         ld a,7
         jp ayw
.nx:     ld a,(state)
         cp ST_WIN
         jr nz,.nw
         ; ---- Siegesfanfare ----
         ld a,(wint)
         cp 48
         jp nc,.off
         inc a
         ld (wint),a
         dec a
         ld b,0
.dv:     cp 6
         jr c,.dd
         sub 6
         inc b
         jr .dv
.dd:     ld c,a
         ld a,13
         sub c
         ld (sndtmp),a
         ld l,b
         ld h,0
         ld de,jingle
         add hl,de
         ld a,(hl)
         call noteper
         ex de,hl
         call tonec
         ld a,(sndtmp)
         call volc
         ld e,0x38
         ld a,7
         jp ayw
.nw:     ld a,(laser)
         or a
         jr z,.nl
         ; ---- Laser: schnell wechselnder hoher Ton ----
         ld a,(frame)
         and 7
         add a,a
         add a,a
         add a,a
         add a,30
         ld l,a
         ld h,0
         call tonec
         ld a,10
         call volc
         ld e,0x38
         ld a,7
         jp ayw
.nl:     ld a,(dynt)
         or a
         jr z,.nf
         ; ---- Zündschnur: helles Knistern ----
         ld a,1
         call noise
         ld a,(frame)
         and 2
         ld a,7
         jr z,.f1
         ld a,3
.f1:     call volc
         ld e,0x1C
         ld a,7
         jp ayw
.nf:     ld a,(state)
         cp ST_PLAY
         jr nz,.off
         ld a,(keys)
         and 8
         jr z,.off
         ; ---- Jetpack: tiefes Rauschen ----
         ld a,(frame)
         and 3
         add a,26
         call noise
         ld a,8
         call volc
         ld e,0x1C
         ld a,7
         jp ayw
.off:    xor a
         call volc
         ld e,0x3C
         ld a,7
         jp ayw

tonec:                           ; HL = Periode Kanal C
         ld e,l
         ld a,4
         call ayw
         ld e,h
         ld a,5
         jp ayw
volc:                            ; A = Lautstärke Kanal C (max. 15)
         cp 16
         jr c,.v
         ld a,15
.v:      ld e,a
         ld a,10
         jp ayw
noise:                           ; A = Rauschperiode
         ld e,a
         ld a,6
         jp ayw

;@MUSIC

; ---------------------------------------------------------------------
txt_title:
         db 3,9,0x46,"HOEHLENRETTER",0
         db 5,5,0x47,"RETTE DEN BERGMANN!",0
         db 7,3,0x45,"Q  SCHUB    O/P  LINKS/RECHTS",0
         db 8,3,0x45,"LEER LASER  A    DYNAMIT",0
         db 10,5,0x46,"LEERTASTE ZUM START",0
         db 0xFF
txt_dead:
         db 6,12,0x42,"AUTSCH!",0
         db 0xFF
txt_win:
         db 4,11,0x44,"GERETTET!",0
         db 6,6,0x47,"LEVEL 1 GESCHAFFT",0
         db 9,6,0x46,"LEERTASTE: NOCHMAL",0
         db 0xFF

; ---------------------------------------------------------------------
state:    db 0
frame:    db 0
timer:    db 0
keys:     db 0
press:    db 0
hx:       db 0
hy:       dw 0
vy:       dw 0
newy:     dw 0
face:     db 0
grounded: db 0
laser:    db 0
spy:      db 0
spdir:    db 0
spalive:  db 0
dynt:     db 0
dynx:     db 0
dyny:     db 0
explt:    db 0
explx:    db 0
exply:    db 0
wallok:   db 1
prow:     db 0
pcol:     db 0
pattr:    db 0
mtick:    db 0
mstep:    db 0
mvola:    db 0
mvolb:    db 0
wint:     db 0
sndtmp:   db 0
lampoff:  db 0
curpal:   db 0xFF
dky0:     db 0
dkc0:     db 0
drow:     db 0
dcnt:     db 0
dmask:    dw 0
bl_x:     db 0
bl_y0:    db 0
bl_y1:    db 0
bl_w:     db 0

font:         incbin "font.bin"
patch_wall:   incbin "patch_wall.bin"
patch_nowall: incbin "patch_nowall.bin"
sprdata:      incbin "sprites.bin"
patch_lan:    incbin "patch_lan.bin"
patch_nolan:  incbin "patch_nolan.bin"
masks:        incbin "masks.bin"
code_end:

; ---- Licht-Paletten in Bank 5 (hinter dem ULA-Bildschirm) ----
         org PALBASE
palettes: incbin "palettes.bin"

; ---- Kollisionskarte in Bank 0 (0xE000) ----
         org CMAP
         incbin "cmap.bin"

; ---- Layer-2-Bild in Bank 9..11 ----
         slot 3,9
         org 0xC000
         incbin "l2a"
         slot 3,10
         org 0xC000
         incbin "l2b"
         slot 3,11
         org 0xC000
         incbin "l2c"
