; RUA - cruzamento com 4 predios.  6502 + MMC5, sem espelho: as 30 linhas da tela sao desenhadas.
;
; Um raio por coluna de tile; cada tile = 1 entre 16384 + paleta propria (nametable + ExRAM).
; A IRQ da linha 119 troca o livro de tiles: em cima janelas/telhado, embaixo lojas/chao.
; Dois buffers: a nametable alterna entre $2000 e $2400 (4 vblanks de envio). A ExRAM e' uma so':
; a IRQ da linha 159 copia as 960 posicoes logo ATRAS do feixe - cada linha de tiles muda depois
; de ja' ter sido mostrada - e a NMI seguinte faz a ultima linha e troca a nametable.
.segment "HEADER"               ; NES 2.0: mapper 5, 1 MB PRG, 1 MB CHR, 32 KB PRG-RAM
  .byte "NES",$1a, 64, 128, $50, $08, $00, $00, $09, $00, $00, $00, $00, $00
lcnt   = $0200                  ; sprites em cada linha da tela
unt    = $6000                  ; PRG-RAM, bancos 0/1: tiles da metade de cima (15x32), de baixo
lnt    = $61e0
oama   = $6800                  ; sprites do quadro; a 2a pagina, em outra ordem, alterna com ela
oamb   = $6900                  ; a cada vblank quando passa de 8 por linha
exb    = $6400                  ; 30x32 bytes de ExRAM
xmap   = $7000                  ; copia das tabelas (igual nos 2 bancos)
loga   = $7400
dtab   = $7700
EXRAM  = $5c00
RADIUS = 78
RMAN   = 56                     ; raio do personagem
WHOT   = 2                      ; banco de PRG-RAM com os lacos do chao
MULA   = $5205
MULB   = $5206
.include "const.inc"
.segment "RAM"
czl:    .res 32
czh:    .res 32
csx:    .res 32
csy:    .res 32
colax:  .res 32
colv:   .res 32                 ; celula atingida
colu:   .res 32                 ; codigo U
colru:  .res 32                 ; posicao na textura (0-255)
cold:   .res 32                 ; classe de compressao
colsky: .res 32                 ; 1 = raio perdido
colw:   .res 32                 ; 1 = tem parede
colpal: .res 32
colvb:  .res 32                 ; codigos V: banco de baixo, de cima, pagina, indice
colvt:  .res 32
colvp:  .res 32
colvl:  .res 32
colpb:  .res 32                 ; bancos de pares: baixo, cima
colpt:  .res 32
coln:   .res 32                 ; linhas de parede embaixo / em cima
colm:   .res 32
colul:  .res 32                 ; metade de cima: indice e pagina dos codigos V, codigo U
colup:  .res 32
coluu:  .res 32
fill:   .res 32                 ; tile vazio do chao, por coluna: calcada ou rua
ocam:   .res 4
trig:   .res 1
dcam:   .res 1                  ; distancia da camera a pe' (255 = cheia)
mbank:  .res 1                  ; banco das vistas do personagem
joyn:   .res 1                  ; botoes apertados agora
mode:   .res 1                  ; 0 dirigindo, 1 a pe', 2 camera indo de um para o outro, 3 andando ate' a porta
nmode:  .res 1
exitrq: .res 1                  ; pediu para sair: freia ate' parar
pkx:    .res 2                  ; carro estacionado (8.8) e sua direcao
pky:    .res 2
cang:   .res 1
m0save: .res 4
tgt:    .res 4                  ; destino da camera ou do personagem (x, y)
tang:   .res 1
tcnt:   .res 1
pkd:    .res 2                  ; distancia ate' o carro
chh:    .res 1                  ; direcao do personagem no mundo
walkt:  .res 1
walking: .res 1
seen:   .res 1                  ; bit 0: carro visivel, bit 1: personagem
NOBJ = 2+10
ozl:    .res NOBJ               ; por objeto (0 carro do jogador, 1 personagem, 2.. transito): distancia, x na tela, y, vista, espelho
ozh:    .res NOBJ
osl:    .res NOBJ
osh:    .res NOBJ
ody:    .res NOBJ
ovw:    .res NOBJ
omir:   .res NOBJ
osa:    .res NOBJ               ; 1a e 2a pagina de CHR (posicao em slot)
osb:    .res NOBJ
ord:    .res NOBJ               ; objetos visiveis, do mais perto para o mais longe
nord:   .res 1
slot:   .res 8                  ; paginas de 1 KB dos sprites; 0-1 = jogador (bits altos 2), 2-7 = carros (bits altos 3)
nslot:  .res 1
slotb:  .res 16                 ; idem, por buffer
prot:   .res 1                  ; 8 = sprites do jogador: nunca piscam
poseb:  .res 2                  ; por buffer: pose do carro dirigido + 1 (0 = a pe')
nbox:   .res 1                  ; carros ja' desenhados: escondem o que esta' atras
boxx0:  .res 8
boxx1:  .res 8
boxy0:  .res 8
boxy1:  .res 8
mnx:    .res 1
mxx:    .res 1
mny:    .res 1
mxy:    .res 1
oldn:   .res 1
; transito
tpxl:   .res 10                 ; centro, 8.8
tpxh:   .res 10
tpyl:   .res 10
tpyh:   .res 10
tth:    .res 10                 ; angulo
tdir:   .res 10                 ; direcao da rua (0-3)
ttx:    .res 10                 ; proximo cruzamento
tact:   .res 10                 ; o que fara' nele: 0 reto, 1 direita, 2 esquerda
tarc:   .res 10                 ; 1 = fazendo a curva
tdl:    .res 10                 ; distancia ate' o centro do cruzamento, ou percurso na curva
tdh:    .res 10
tv:     .res 10                 ; velocidade
tlk:    .res 10                 ; cruzamento reservado ($ff = nenhum)
twt:    .res 10                 ; ha' quanto tempo esta' parado atras do jogador
tsee:   .res 10                 ; apareceu no ultimo quadro
lock:   .res 9
rnd:    .res 1
ti:     .res 1
flim:   .res 2
llim:   .res 1
blk:    .res 1
tblk:   .res 10
kind:   .res 1
bfk:    .res 2                  ; por buffer: alternar paginas, bancos de sprites, paleta 2
bp1:    .res 2
bp2:    .res 2
bp3:    .res 2
snap:   .res 32                 ; por buffer: camera, angulo e carro do quadro (conferido pelos testes)
.zeropage
vbl:    .res 1
frames: .res 1
angle:  .res 1
angv:   .res 1
state:  .res 1                  ; 0 livre, 1-4 envio, 5 espera a copia da ExRAM, 6 troca
front:  .res 1
mask:   .res 1
rbank:  .res 1
upbank: .res 1
irqn:   .res 1
exlim:  .res 1
joy:    .res 1
lastv:  .res 1
tt:     .res 1
posx:   .res 3
posy:   .res 3
carx:   .res 3                  ; carro, 8.16
cary:   .res 3
ncar:   .res 6                  ; posicao em teste
m0:     .res 1                  ; contas de 24 bits
m1:     .res 1
m2:     .res 1
acc:    .res 2
dx_:    .res 2
dy_:    .res 2
uppair: .res 1                  ; envio: proximo par de linhas (0-14)
upn:    .res 1
live:   .res 1                  ; buffer na tela
liveflk: .res 1
oi:     .res 1
back_:  .res 1
yaw:    .res 1
frame_: .res 1
tile_:  .res 1
oox:    .res 1
ooy:    .res 1
np_:    .res 2
vx:     .res 4                  ; deslocamento por meio quadro (x, y)
bx:     .res 2
by:     .res 2
spd:    .res 1
rev:    .res 1                  ; 1 = de re'
steer:  .res 1                  ; -16..16
angf:   .res 1                  ; fracao do angulo
olda:   .res 1
good:   .res 1
dtry:   .res 1
brad:   .res 1
oldf:   .res 1
upvec:  .res 2
lamp:   .res 1                  ; cor da lanterna; por buffer
enghi:  .res 1
sl:     .res 1
sh:     .res 1
t0:     .res 1
t1:     .res 1
dxl:    .res 1
dxh:    .res 1
dyl:    .res 1
dyh:    .res 1
sxl:    .res 1
sxh:    .res 1
syl:    .res 1
syh:    .res 1
stepx:  .res 1
stepy:  .res 1
stepyh: .res 1
cell:   .res 1
cellh:  .res 1
mp:     .res 2
ysave:  .res 1
fxp:    .res 1
fyp:    .res 1
rl:     .res 1
rh:     .res 1
zl:     .res 1
zh:     .res 1
lv:     .res 1
ai:     .res 1
pl:     .res 2
ph:     .res 2
p:      .res 2
q:      .res 2
row:    .res 1
cnt:    .res 1
left:   .res 1
right:  .res 1
grp:    .res 1
grpn:   .res 1
axis:   .res 1
fl:     .res 1                  ; coordenada do chao, 24 bits, e passo por tile
fm:     .res 1
fh:     .res 1
ty:     .res 1                  ; typ[fh] (menos 1 se o passo for negativo: o carry repoe)
axs:    .res 1                  ; 0 lista 0 (acode), 16 lista 1 (bcode)
fsw:    .res 1                  ; lista 0 = eixo y
uy:     .res 1                  ; copia dos carros no fundo: linha, coluna, altura, largura
uc:     .res 1
uh:     .res 1
uw:     .res 1
wbk:    .res 1                  ; banco de PRG-RAM que as interrupcoes devem repor
dl:     .res 1
dm:     .res 1
dh:     .res 1
vc:     .res 15
vd:     .res 15
a7:     .res 1                  ; angulos & 127
v7:     .res 1
acode:  .res 32
bcode:  .res 32

.segment "DATA"
.incbin "prg.bin"
.segment "PAD"
.incbin "prgobj.bin", 0, $5000
.segment "CHR"
.incbin "chr.bin"

.segment "XCODE"
.include "extra.inc"

init:
  lda #0
  sta rbank
@bank:
  lda rbank
  sta $5113
  lda #B_CAR
  sta $5114
  lda #0
  sta p
  sta q
  lda #$97
  sta p+1
  lda #>xmap
  sta q+1
  ldx #9
  ldy #0
: lda (p),y
  sta (q),y
  iny
  bne :-
  inc p+1
  inc q+1
  dex
  bne :-
  lda #0                        ; camadas das linhas da rua
  tay
: .repeat 4, I
  sta c0m+I*256,y
  .endrepeat
  iny
  bne :-
  inc rbank
  lda rbank
  cmp #2
  bne @bank
  lda #0
  sta rbank
  sta $5113
  lda #$3f
  sta $2006
  lda #0
  sta $2006
  tax
: lda pal,x
  sta $2007
  inx
  cpx #16
  bne :-
  ldx #0
: lda spal,x
  sta $2007
  inx
  cpx #16
  bne :-
  ldx #0
  lda #$20                      ; nametables e atributos zerados
  sta $2006
  lda #0
  sta $2006
  ldy #8
  tax
: sta $2007
  inx
  bne :-
  dey
  bne :-
  lda #128                      ; 3 primeiros tiles da scanline 0 vem do banco comum: vazio = ceu
  jsr chrblank
  jsr tinit
  lda #$0b                      ; som: pulso 1 (motor), pulso 2 (buzina) e ruido (batida)
  sta $4015
  lda #$08
  sta $4001
  lda #STARTA
  sta angle
  sta chh
  lda #255
  sta dcam
  lda #<CARX
  sta pkx
  lda #>CARX
  sta pkx+1
  lda #<CARY
  sta pky
  lda #>CARY
  sta pky+1
  lda #CARA
  sta cang
  lda #1
  sta mode
  lda #<STARTX
  sta carx+1
  lda #>STARTX
  sta carx+2
  lda #<STARTY
  sta cary+1
  lda #>STARTY
  sta cary+2
  rts
chrblank:                       ; fundo comum (3 primeiros tiles da scanline 0): pagina vazia 512
  lda #2
  sta $5130
  lda #0
  sta $5128
  sta $5129
  sta $512a
  sta $512b
  rts
; joy: 7 A, 6 B, 5 select, 4 start, 3 cima, 2 baixo, 1 esquerda, 0 direita
; ------------------------------------------------------------------- carrinho ---
; carx/cary = centro do carro (8.16).  A camera fica DIST celulas atras, na mesma direcao.
SPMAX = 250                     ; velocidade: 1/4096 celula por vblank (250 = 46 km/h)
RVMAX = 90
STMAX = 16
update:                         ; um quadro de logica
  lda joy
  tax
  eor trig
  and joy
  sta joyn
  stx trig
  lda mode
  beq drive
  cmp #1
  bne :+
  jmp foot
: cmp #2
  bne :+
  jmp trans
: jmp todoor
drive:
  lda joyn
  and #$30
  beq :+
  lda #1
  sta exitrq
: lda exitrq
  beq @go
  lda #4                        ; freando para sair
  ldx rev
  beq :+
  lda #8
: sta joy
  lda spd
  bne @go
  jsr exitcar
  bcs @go                       ; sem espaco para sair
  rts
@go:
  lda tt
  bne :+
  jmp placed
: sta cnt
  lda #TAIL
  sta lamp
@vb:                            ; velocidade e volante, 1 passo por vblank
  lda joy
  and #$88                      ; cima ou A: acelera
  beq @nogas
  lda rev
  bne @brake
  lda spd
  cmp #SPMAX
  bcs @steer
  adc #2
  sta spd
  bne @steer
@nogas:
  lda joy
  and #$44                      ; baixo ou B: freia; parado, da' re'
  beq @coast
  lda rev
  beq @brake
  lda spd
  cmp #RVMAX
  bcs @steer
  adc #2
  sta spd
  bne @steer
@brake:
  lda #BRAKE
  sta lamp
  lda spd
  sec
  sbc #5
  bcs :+
  lda #0
: sta spd
  bne @steer
  lda exitrq                    ; parando para sair: nao engata a re'
  beq :+
  lda #0
  sta joy
  sta rev
  beq @steer
: lda rev
  eor #1
  sta rev
  jmp @steer
@coast:
  lda spd
  beq :+
  dec spd
  bne @steer
: lda #0
  sta rev
@steer:
  lda joy
  and #3
  cmp #1
  beq @right
  cmp #2
  beq @left
  lda steer                     ; solto: volta ao centro
  beq @vbn
  bmi @inc
  bpl @dec
@right:
  lda steer
  cmp #STMAX
  beq @vbn
@inc:
  inc steer
  inc steer
  jmp @vbn
@left:
  lda steer
  cmp #<(-STMAX)
  beq @vbn
@dec:
  dec steer
  dec steer
@vbn:
  dec cnt
  beq :+
  jmp @vb
:
  lda rev
  beq :+
  lda #REVL
  sta lamp
:                               ; guinada = |volante| * rate[vel] * tt, em 1/256 de unidade de angulo
  lda steer
  bne :+
  jmp @noturn
: bpl :+
  eor #$ff
  clc
  adc #1
: sta MULA
  lda spd
  lsr
  lsr
  lsr
  tay
  lda rate,y
  sta MULB
  lda MULA
  ldy MULB
  sty t1
  sta MULA                      ; (t1:A) * tt
  lda tt
  sta MULB
  lda MULA
  sta sl
  lda MULB
  sta sh
  lda t1
  beq :+
  lda sh
  clc
  adc tt
  sta sh
: lda angle
  sta olda
  lda angf
  sta oldf
  lda steer
  asl
  lda #0
  rol
  eor rev
  bne @neg
  lda angf
  clc
  adc sl
  sta angf
  lda angle
  adc sh
  sta angle
  jmp @turned
@neg:
  lda angf
  sec
  sbc sl
  sta angf
  lda angle
  sbc sh
  sta angle
@turned:
  jsr tryturn
@noturn:
  lda spd
  bne :+
  jmp placed
: ldy angle
  ldx #0
  jsr veloc
  lda angle
  sec
  sbc #64
  tay
  ldx #2
  jsr veloc
  jsr mvloop
  cmp #1
  beq @scrape
  bcc placed
  lda spd                       ; batida
  cmp #60
  bcc :+
  lda #%00000011
  sta $400c
  lda #$0d
  sta $400e
  lda #$08
  sta $400f
: lda spd
  lsr
  lsr
  sta spd
  jmp placed
@scrape:
  lda spd
  lsr
  lsr
  sta t0
  lda spd
  sec
  sbc t0
  sta spd
placed:                         ; posicao final da camera, sempre exata
  jsr carnew
  jsr camera
  lda angle
  sec
  sbc #64
  sta angv
  lda spd                       ; motor
  lsr
  lsr
  lsr
  tay
  lda engl,y
  sta $4002
  lda engh,y
  cmp enghi
  beq :+
  sta enghi
  sta $4003
: lda #$72
  cpy #0
  beq :+
  lda #$73
: sta $4000
  rts

veloc:                          ; Y = angulo, X = 0/2: metade de vel * cos * tt, com sinal -> vx,x
  lda spd
  sta MULA
  lda cosm,y
  sta MULB
  lda MULA
  sta t0
  lda MULB
  lsr
  ror t0
  lsr
  ror t0
  lsr
  ror t0
  lsr
  ror t0
  sta t1                        ; t1:t0 = 1/65536 celula por vblank (12 bits)
  lda #0
  sta vx,x
  sta vx+1,x
  sty ysave
  ldy tt
: lda vx,x
  clc
  adc t0
  sta vx,x
  lda vx+1,x
  adc t1
  sta vx+1,x
  dey
  bne :-
  lsr vx+1,x
  ror vx,x
  ldy ysave
  lda offh,y                    ; sinal do cosseno
  asl
  lda #0
  rol
  eor rev
  beq :+
  lda #0
  sec
  sbc vx,x
  sta vx,x
  lda #0
  sbc vx+1,x
  sta vx+1,x
: rts

tryturn:                        ; aceita ou desfaz o angulo novo
  jsr carnew                    ; gira em torno do carro/personagem
  jsr trycar
  bcc :+
  jsr camcar                    ; a camera bateria: gira em torno dela
  jsr trycar
  bcc :+
  lda olda
  sta angle
  lda oldf
  sta angf
: rts
mvloop:                         ; 2 passos de (vx, vy): A = 0 livre, 1 raspou, 2 bateu
  lda #0
  sta oi
  lda #2
  sta cnt
@mv:
  jsr carnew
  jsr addx
  jsr addy
  jsr trycar
  bcc @mvn
  jsr carnew                    ; raspa na parede: um eixo de cada vez
  jsr addx
  jsr trycar
  bcc @scrape
  jsr carnew
  jsr addy
  jsr trycar
  bcc @scrape
  lda #2
  rts
@scrape:
  lda #1
  sta oi
@mvn:
  dec cnt
  bne @mv
  lda oi
  rts

; ---------------------------------------------------------------- a pe' ---
; A pe', carx/cary = personagem; o carro fica em pkx/pky.
WALK = 72                       ; mesma unidade da velocidade do carro
RCAR = 90                       ; raio do carro estacionado
NEAR = 300                      ; distancia para entrar
stride:                         ; uma fase da passada por quadro desenhado
  ldx walkt
  inx
  cpx #NPH
  bcc :+
  ldx #0
: stx walkt
  rts
foot:
  jsr carnew
  jsr pkdist
  sta pkd
  stx pkd+1
  lda joyn                      ; Start, Select ou A perto do carro: entra
  and #$b0
  beq @noenter
  lda pkd
  cmp #<NEAR
  lda pkd+1
  sbc #>NEAR
  bcs @noenter
  jmp enter
@noenter:
  lda #0
  sta walking
  sta sh                        ; direcao relativa a' camera
  bit joy
  bvs @strafe
  lda joy
  and #3
  beq @dir
  lsr
  bcc @left
  lda angle
  clc
  adc tt
  jmp :+
@left:
  lda angle
  sec
  sbc tt
: sta angle
@dir:
  lda joy
  and #$0c
  beq @still
  cmp #8
  beq @walk
  lda #128                      ; para tras: vira de frente para a camera
  sta sh
  bne @walk
@strafe:
  lda joy
  and #$0f
  tax
  lda dirtab,x
  bmi @back
  bne @sd
  cpx #8
  beq @sd
  bne @still
@back:
@sd:
  sta sh
@walk:
  inc walking
@still:
  lda walking
  bne :+
  sta walkt
  jmp footend
: jsr stride
  lda angle
  clc
  adc sh
  sta chh
  sta ai
  lda tt
  beq footend
  lda #WALK
  sta spd
  lda #0
  sta rev
  ldy ai
  ldx #0
  jsr veloc
  lda ai
  sec
  sbc #64
  tay
  ldx #2
  jsr veloc
  jsr mvloop
footend:
  jsr footcam
quiet:
  lda #0
  sta spd
  sta steer
  lda angle
  sec
  sbc #64
  sta angv
  lda #$30                      ; motor desligado
  sta $4000
  lda #$ff
  sta enghi
  rts
; indice: cima 8, baixo 4, esquerda 2, direita 1
dirtab: .byte 0,64,<(-64),0, 128,96,160,128, 0,32,<(-32),0, 0,64,<(-64),0

enter:                          ; porta mais proxima: carro +- DIST/4 para o lado
  lda cang
  sec
  sbc #64
  jsr doorpt
  jsr doordist
  sta m0
  stx m1
  ldx #3
: lda dx_,x
  sta tgt,x
  dex
  bpl :-
  lda cang
  clc
  adc #64
  jsr doorpt
  jsr doordist
  cmp m0
  txa
  sbc m1
  bcs :++
  ldx #3
: lda dx_,x
  sta tgt,x
  dex
  bpl :-
: lda #3
  sta mode
  rts

doorpt:                         ; A = direcao: dx_,dy_ = pk + desloc/4
  tay
  ldx #0
  jsr :+
  tya
  sec
  sbc #64
  tay
  ldx #2
: lda offh,y
  sta t1
  lda offl,y
  sta t0
  lda t1
  cmp #$80
  ror t1
  ror t0
  lda t1
  cmp #$80
  ror t1
  ror t0
  lda pkx,x
  clc
  adc t0
  sta dx_,x
  lda pkx+1,x
  adc t1
  sta dx_+1,x
  rts
doordist:                       ; |car - dx_| + |...| -> X:A
  ldx #3
: lda dx_,x
  sta bx,x
  dex
  bpl :-
  jmp dist
pkdist:                         ; distancia aproximada de ncar ao carro estacionado -> X:A
  ldx #3
: lda pkx,x
  sta bx,x
  dex
  bpl :-
dist:
  lda ncar+1
  sec
  sbc bx
  sta t0
  lda ncar+2
  sbc bx+1
  jsr absa
  sta sl
  stx sh
  lda ncar+4
  sec
  sbc by
  sta t0
  lda ncar+5
  sbc by+1
  jsr absa
  sta t0
  stx t1
  cmp sl                        ; maior + menor/2
  txa
  sbc sh
  bcs @y
  lsr t1
  ror t0
  jmp @sum
@y:
  lsr sh
  ror sl
@sum:
  lda sl
  clc
  adc t0
  tay
  lda sh
  adc t1
  tax
  tya
  rts
absa:                           ; |A:t0| -> X:A
  tax
  bpl :+
  lda #0
  sec
  sbc t0
  sta t0
  stx t1
  lda #0
  sbc t1
  tax
: lda t0
  rts

todoor:                         ; anda sozinho ate' a porta, com a camera parada
  jsr stride
  lda #1
  sta walking
  lda tt                        ; passo maximo, 1/256 celula
  asl
  asl
  asl
  sta cnt
  ldx #0
  ldy #0
  sty m2
  jsr @axis
  ldx #3
  ldy #2
  jsr @axis
  ldx m2                        ; bits: 1 +x, 2 -x, 4 +y, 8 -y
  beq @in
  lda facetab,x
  sta chh
  jmp quiet
@in:
  jsr doorsnd
  ldx #3
: lda pkx,x
  sta dx_,x
  dex
  bpl :-
  lda pkx                       ; destino: camera atras do carro
  sta ncar+1
  lda pkx+1
  sta ncar+2
  lda pky
  sta ncar+4
  lda pky+1
  sta ncar+5
  jsr camsave
  lda angle
  pha
  lda cang
  sta angle
  sta tang
  jsr camera
  pla
  sta angle
  jsr camtgt
  lda #0
  sta nmode
  jmp gotrans
@axis:                          ; carx,x aproxima de tgt,y
  lda tgt,y
  sec
  sbc carx+1,x
  sta t0
  lda tgt+1,y
  sbc carx+2,x
  sta t1
  ora t0
  beq @done
  lda t1
  bmi @negd
  bne @plus
  lda t0
  cmp cnt
  bcc @snap
@plus:
  lda carx+1,x
  clc
  adc cnt
  sta carx+1,x
  bcc :+
  inc carx+2,x
: lda axbit,y
  bne @mark
@negd:
  cmp #$ff
  bne @minus
  lda t0
  eor #$ff
  cmp cnt
  bcc @snap
@minus:
  lda carx+1,x
  sec
  sbc cnt
  sta carx+1,x
  bcs :+
  dec carx+2,x
: lda axbit+1,y
@mark:
  ora m2
  sta m2
  rts
@snap:
  lda tgt,y
  sta carx+1,x
  lda tgt+1,y
  sta carx+2,x
@done:
  rts
axbit:   .byte 1,2,4,8
facetab: .byte 0,0,128,0, 64,32,96,0, 192,224,160,0, 0,0,0,0

camsave:                        ; ocam = camera atual
  lda posx+1
  sta ocam
  lda posx+2
  sta ocam+1
  lda posy+1
  sta ocam+2
  lda posy+2
  sta ocam+3
  rts
camtgt:                         ; tgt = camera nova; volta a' antiga
  lda posx+1
  sta tgt
  lda posx+2
  sta tgt+1
  lda posy+1
  sta tgt+2
  lda posy+2
  sta tgt+3
  lda ocam
  sta posx+1
  lda ocam+1
  sta posx+2
  lda ocam+2
  sta posy+1
  lda ocam+3
  sta posy+2
  rts
gotrans:
  lda #2
  sta mode
  lda #6
  sta tcnt
  jmp quiet

exitcar:                        ; C = 1: nenhum lado livre
  lda #0
  sta exitrq
  sta rev
  sta steer
  lda angle
  sta cang
  sta tang
  sta chh
  ldx #1
: lda carx+1,x
  sta pkx,x
  lda cary+1,x
  sta pky,x
  dex
  bpl :-
  jsr camsave
  ldx #3
: lda ocam,x
  sta m0save,x
  dex
  bpl :-
  lda angle                     ; lado do motorista, depois o outro
  sec
  sbc #64
  jsr @try
  bcc @ok
  lda angle
  clc
  adc #64
  jsr @try
  bcc @ok
  rts
@ok:
  lda #255
  sta dcam
  jsr footcam
  ldx #3
: lda m0save,x
  sta ocam,x
  dex
  bpl :-
  jsr camtgt
  lda #0
  sta walkt
  sta walking
  lda #1
  sta nmode
  jsr doorsnd
  jsr gotrans
  clc
  rts
@try:
  jsr doorpt
  lda #0
  sta ncar
  sta ncar+3
  lda dx_
  sta ncar+1
  lda dx_+1
  sta ncar+2
  lda dy_
  sta ncar+4
  lda dy_+1
  sta ncar+5
  jmp tryman
doorsnd:
  lda #%00000001
  sta $400c
  lda #$0a
  sta $400e
  lda #$08
  sta $400f
  rts

trans:                          ; camera: metade do que falta a cada quadro
  dec tcnt
  bne @half
  ldx #1
: lda tgt,x
  sta posx+1,x
  lda tgt+2,x
  sta posy+1,x
  dex
  bpl :-
  lda tang
  sta angle
  lda #0
  sta angf
  lda nmode
  sta mode
  bne @end
  ldx #1                        ; ao volante
: lda pkx,x
  sta carx+1,x
  lda pky,x
  sta cary+1,x
  dex
  bpl :-
  lda #0
  sta carx
  sta cary
  sta spd
  sta rev
  sta exitrq
@end:
  jmp quiet
@half:
  ldx #0
  ldy #0
  jsr @h
  ldx #3
  ldy #2
  jsr @h
  lda tang
  sec
  sbc angle
  cmp #$80
  ror
  clc
  adc angle
  sta angle
  jmp quiet
@h:
  lda tgt,y
  sec
  sbc posx+1,x
  sta t0
  lda tgt+1,y
  sbc posx+2,x
  cmp #$80
  ror
  ror t0
  sta t1
  lda posx+1,x
  clc
  adc t0
  sta posx+1,x
  lda posx+2,x
  adc t1
  sta posx+2,x
  rts

addx:
  ldx #0
  ldy #0
  beq addv
addy:
  ldx #3
  ldy #2
addv:                           ; ncar,x += vx,y (16 bits com sinal)
  lda ncar,x
  clc
  adc vx,y
  sta ncar,x
  lda ncar+1,x
  adc vx+1,y
  sta ncar+1,x
  lda vx+1,y
  bmi :+
  lda ncar+2,x
  adc #0
  sta ncar+2,x
  rts
: lda ncar+2,x
  adc #$ff
  sta ncar+2,x
  rts
carnew:
  ldx #5
: lda carx,x
  sta ncar,x
  dex
  bpl :-
  rts
camcar:                         ; ncar = camera atual + deslocamento no angulo novo
  ldx #0
  ldy angle
  jsr :+
  ldx #3
  lda angle
  sec
  sbc #64
  tay
: lda #0
  sta ncar,x
  lda posx+1,x
  clc
  adc offl,y
  sta ncar+1,x
  lda posx+2,x
  adc offh,y
  sta ncar+2,x
  rts
camera:                         ; posx/posy = ncar - deslocamento
  ldx #0
  ldy angle
  jsr :+
  ldx #3
  lda angle
  sec
  sbc #64
  tay
: lda ncar+1,x
  sec
  sbc offl,y
  sta posx+1,x
  lda ncar+2,x
  sbc offh,y
  sta posx+2,x
  rts
trycar:                         ; C = 0: carro, camera e meio do caminho livres -> aceita ncar
  lda mode
  cmp #1
  bne :+
  jmp tryman
:
  lda posx+1
  sta ocam
  lda posx+2
  sta ocam+1
  lda posy+1
  sta ocam+2
  lda posy+2
  sta ocam+3
  jsr camera
  lda ncar+1
  ldy ncar+2
  sta bx
  sty bx+1
  lda ncar+4
  ldy ncar+5
  sta by
  sty by+1
  jsr boxsolid
  bcs @no
  lda posx+1
  ldy posx+2
  sta bx
  sty bx+1
  lda posy+1
  ldy posy+2
  sta by
  sty by+1
  jsr boxsolid
  bcs @no
  ldx #0
  ldy #0
@mid:
  lda ncar+1,x
  clc
  adc posx+1,x
  sta bx,y
  lda ncar+2,x
  adc posx+2,x
  lsr
  sta bx+1,y
  lda bx,y
  ror
  sta bx,y
  ldx #3
  iny
  iny
  cpy #4
  bne @mid
  jsr boxsolid
  bcs @no
  lda mode
  bne @accept
  jsr thit
  bcs @no
@accept:
  ldx #5
: lda ncar,x
  sta carx,x
  dex
  bpl :-
  clc
  rts
@no:
  lda ocam
  sta posx+1
  lda ocam+1
  sta posx+2
  lda ocam+2
  sta posy+1
  lda ocam+3
  sta posy+2
  sec
  rts
tryman:                         ; a pe': so' o corpo importa (a camera se ajeita)
  lda ncar+1
  ldy ncar+2
  sta bx
  sty bx+1
  lda ncar+4
  ldy ncar+5
  sta by
  sty by+1
  lda #RMAN
  jsr boxr
  bcs @no
  lda mode
  cmp #1
  bne @accept
  jsr thit
  bcs @no
  jsr pkdist                    ; nao atravessa o carro estacionado
  cpx #0
  bne @accept
  cmp #RCAR
  bcs @accept
  ldy pkd+1                     ; ja' estava colado: so' pode afastar
  bne @no
  cmp pkd
  bcc @no
@accept:
  ldx #5
: lda ncar,x
  sta carx,x
  dex
  bpl :-
  clc
  rts
@no:
  sec
  rts

; camera a pe': gira em volta do personagem, que nao sai do lugar; se houver predio atras, chega mais perto
footcam:
  jsr carnew
  lda #0
  sta good
  lda #32
  sta dtry
@far:
  jsr camtest
  bcs @ref
  lda dtry
  sta good
  clc
  adc #32
  bcs @full
  sta dtry
  bne @far
@full:
  lda #255
  sta dtry
  jsr camtest
  bcs @ref
  lda #255
  sta good
  bne @done
@ref:                           ; bateu: refina 2 vezes
  lda #16
  jsr @half
  lda #8
  jsr @half
  jmp @done
@half:
  clc
  adc good
  sta dtry
  jsr camtest
  bcs :+
  lda dtry
  sta good
: rts
@done:                          ; aproxima na hora, afasta aos poucos
  lda tt
  asl
  asl
  asl
  adc dcam
  bcc :+
  lda #255
: cmp good
  bcc :+
  lda good
: sta dcam
  sta dtry
  cmp #255
  bne camat
  jmp camera                    ; distancia cheia: exata
camat:                          ; posx/posy = ncar - deslocamento * dtry/256
  ldx #0
  ldy angle
  jsr :+
  ldx #3
  lda angle
  sec
  sbc #64
  tay
: lda offl,y
  sta m0
  lda offh,y
  sta t1
  bpl :+
  lda #0
  sec
  sbc m0
  sta m0
  lda #0
  sbc offh,y
: sta MULA                      ; parte alta (0 ou 1) * dtry
  lda dtry
  sta MULB
  lda MULA
  sta m1
  lda m0
  sta MULA
  lda dtry
  sta MULB
  lda MULB
  clc
  adc m1
  sta m0
  lda #0
  adc #0
  sta m1
  lda t1
  bmi :+
  lda ncar+1,x
  sec
  sbc m0
  sta posx+1,x
  lda ncar+2,x
  sbc m1
  sta posx+2,x
  rts
: lda ncar+1,x
  clc
  adc m0
  sta posx+1,x
  lda ncar+2,x
  adc m1
  sta posx+2,x
  rts
camtest:                        ; C = 1: camera a dtry cairia num predio
  jsr camat
  lda posx+1
  ldy posx+2
  sta bx
  sty bx+1
  lda posy+1
  ldy posy+2
  sta by
  sty by+1
  lda #28
  bne boxr

boxsolid:                       ; caixa de raio RADIUS em bx,by: C = 1 se tocar em predio
  lda #RADIUS
boxr:                           ; idem, raio A
  sta brad
  lda bx
  sec
  sbc brad
  lda bx+1
  sbc #0
  sta sl
  lda bx
  clc
  adc brad
  lda bx+1
  adc #0
  sta sh
  lda by
  sec
  sbc brad
  lda by+1
  sbc #0
  jsr @row
  bcs @r
  lda by
  clc
  adc brad
  lda by+1
  adc #0
@row:
  cmp #32
  bcs @r
  sta t0
  lda sl
  cmp #32
  bcs @r
  sta t1
  lda t0
  jsr mapat
  bmi @hit
  lda sh
  cmp #32
  bcs @r
  sta t1
  lda t0
  jsr mapat
  bmi @hit
  clc
@r:
  rts
@hit:
  sec
  rts

dosnap:
  lda rbank
  asl
  asl
  asl
  asl
  tay
  ldx #11
: lda posx,x
  sta snap,y
  iny
  dex
  bpl :-
  lda angle
  sta snap,y
  rts
; projeta um ponto do mundo (bx, by) para a camera
; -> ozl/ozh, osl/osh, ody, lv; C = 1: fora da vista.  X = objeto
project1:
  stx kind
  lda bx
  sec
  sbc posx+1
  sta dx_
  lda bx+1
  sbc posx+2
  sta dx_+1
  lda by
  sec
  sbc posy+1
  sta dy_
  lda by+1
  sbc posy+2
  sta dy_+1
  lda #0
  sta acc
  sta acc+1
  ldy angle                     ; z = dx cos + dy sen
  ldx #0
  clc
  jsr mulacc
  ldy angv
  ldx #2
  clc
  jsr mulacc
  ldx kind
  lda acc+1
  bmi @out
  bne :+
  lda acc
  cmp #160                      ; perto demais
  bcc @out
: lda acc
  sta ozl,x
  lda acc+1
  sta ozh,x
  lda #0
  sta acc
  sta acc+1
  ldy angv                      ; x = dy cos - dx sen
  ldx #0
  sec
  jsr mulacc
  ldy angle
  ldx #2
  clc
  jsr mulacc
  ldx kind
  lda acc+1
  sta back_                     ; sinal
  bpl :+
  lda #0
  sec
  sbc acc
  sta acc
  lda #0
  sbc acc+1
  sta acc+1
: lda acc                       ; |x| * 176 / z
  sta MULA
  lda #176
  sta MULB
  lda MULA
  sta m0
  lda MULB
  sta m1
  lda acc+1
  sta MULA
  lda #176
  sta MULB
  lda MULA
  clc
  adc m1
  sta m1
  lda MULB
  adc #0
  sta m2
  lda m1
  cmp ozl,x
  lda m2
  sbc ozh,x
  bcc :+
@out:
  sec
  rts
: ldy #8
@div:
  asl m0
  rol m1
  rol m2
  lda m1
  sec
  sbc ozl,x
  sta t0
  lda m2
  sbc ozh,x
  bcc :+
  sta m2
  lda t0
  sta m1
  inc m0
: dey
  bne @div
  lda back_
  bmi @neg
  lda m0
  clc
  adc #128
  sta osl,x
  lda #0
  adc #0
  sta osh,x
  beq @y
  bne @y
@neg:
  lda #128
  sec
  sbc m0
  sta osl,x
  lda #0
  sbc #0
  sta osh,x
@y:
  clc
  rts

mulacc:                         ; acc +- dx_,x (8.8 com sinal) * cos(Y); C = 1: subtrai
  lda #0
  rol
  lsr
  ror                           ; bit 7 = subtrair
  eor offh,y                    ; sinal do cosseno
  eor dx_+1,x
  and #$80
  sta t1                        ; sinal do resultado
  lda dx_+1,x
  bpl :+
  lda #0
  sec
  sbc dx_,x
  sta m0
  lda #0
  sbc dx_+1,x
  jmp :++
: lda dx_,x
  sta m0
  lda dx_+1,x
: sta m1
  lda cosm,y
  sta MULA
  lda m0
  sta MULB
  lda MULB
  sta m0                        ; lo*c >> 8
  lda m1
  sta MULB
  lda MULA
  clc
  adc m0
  sta m0
  lda MULB
  adc #0
  sta m1
  lda t1
  bmi :+
  lda acc
  clc
  adc m0
  sta acc
  lda acc+1
  adc m1
  sta acc+1
  rts
: lda acc
  sec
  sbc m0
  sta acc
  lda acc+1
  sbc m1
  sta acc+1
  rts

setview:                        ; X = objeto, A = direcao dele no mundo -> vista, espelho, dy
  ldy #B_MAN
  sty mbank
  sec
  sbc angle
  sta t0
  ldy #B_CAR
  cpx #1
  bne :+
  ldy #B_MAN
: sty $5114
  lda osl,x                     ; desconta o angulo em que ele aparece na tela
  sec
  sbc #128
  tay
  lda osh,x
  sbc #0
  bmi @l
  lda t0
  sec
  sbc $8b00,y
  jmp @r
@l:
  tya
  eor #$ff
  tay
  iny
  lda t0
  clc
  adc $8b00,y
@r:
  cpx #1
  beq @man
  clc                           ; carro: 16 direcoes
  adc #8
  lsr
  lsr
  lsr
  lsr
  ldy #16
  cmp #9
  bcs @mir
  bcc @dir
@man:                           ; personagem: 8
  clc
  adc #16
  lsr
  lsr
  lsr
  lsr
  lsr
  ldy #8
  cmp #5
  bcc @dir
@mir:
  sta t0
  tya
  sec
  sbc t0
  ldy #$40
  bne :+
@dir:
  ldy #0
: sta yaw
  tya
  sta omir,x
  lda ozl,x
  sta zl
  lda ozh,x
  sta zh
  jsr zlog
  sta lv
  tay
  lda $8900,y                   ; tamanho
  cpx #1
  beq :+
  sta t0                        ; carro: tamanho*9 + direcao
  asl
  asl
  asl
  adc t0
  adc yaw
  jmp @idx
: cmp #5                        ; personagem: (tamanho*7 + fase)*5 + direcao
  bcc :+
  ldy #B_MAN+1
  sty mbank
  sty $5114
  sbc #5
: sta t0
  asl
  adc t0
  asl
  adc t0
  adc frame_
  sta t0
  asl
  asl
  adc t0
  adc yaw
@idx:
  sta ovw,x
  tay
  lda $8500,y
  sta t0
  sty ysave
  ldy lv
  lda $8a00,y
  sec
  sbc t0
  sta ody,x
  ldy ysave
  lda $8300,y                   ; paginas de CHR
  cpx #1
  bne @cpg
  sta slot
  adc #0                        ; C = 1 (cpx)
  sta slot+1
  lda #0
  sta osa+1
  lda #1
  sta osb+1
  clc
  rts
@cpg:
  cpx #0
  beq @pg                       ; vermelho
  clc
  adc #NVP                      ; taxi, prata
  sta t1
  txa
  lsr
  lda t1
  bcc @pg
  adc #NVP-1
@pg:
  sta t1
  lda $8200,y
  sta cnt
  jsr getslot
  bcs @r9
  sta osa,x
  lda cnt
  cmp #33
  bcc @r9
  inc t1
  jsr getslot
  bcs @r9
  sta osb,x
@r9:
  rts
getslot:                        ; pagina t1 -> A = posicao; C = 1: as 6 estao ocupadas
  ldy #2
: cpy nslot
  bcs @new
  lda slot,y
  cmp t1
  beq @ok
  iny
  bne :-
@new:
  cpy #8
  bcs @no
  lda t1
  sta slot,y
  inc nslot
@ok:
  tya
  clc
@no:
  rts
slotil: .byte $00,$40,$80,$c0,$01,$41,$81,$c1
  .assert NPH = 6 && NT = 10, error

; monta os sprites do quadro (depois da troca: usa czl/czh e o buffer livre)
sprites:
  lda #0
  tax
: sta lcnt,x
  inx
  bne :-
  sta nord
  sta nbox
  sta prot
  sta seen
  sta oi
  sta q
  ldx rbank
  sta bfk,x
  lda #$0f
  sta bp1,x
  lda #2
  sta nslot
  lda mode
  bne @foot
  lda #CBODY                    ; dirigindo: carro do jogador = objeto 0, sempre no mesmo lugar
  sta bp2,x
  lda lamp
  sta bp3,x
  lda #4
  sta slot
  lda #5
  sta slot+1
  lda #<DISTW
  sta ozl
  lda #>DISTW
  sta ozh
  ldx #0
  jsr addobj
  jmp @traf
@foot:
  lda #FP1
  sta bp2,x
  lda #FP2
  sta bp3,x
  ldx #3                        ; carro estacionado
: lda pkx,x
  sta bx,x
  dex
  bpl :-
  ldx #0
  jsr project1
  bcs @man
  jsr addobj
@man:
  lda walking                   ; fase: 0 parado, 1.. correndo
  beq :+
  ldx walkt
  inx
  txa
: sta frame_
  lda mode
  cmp #1
  bne @world
  ldx #1                        ; a pe': sempre no centro
  lda dcam                      ; distancia = dcam/256 * DISTW (505 = 2*252.5)
  sta MULA
  lda #<(DISTW/2+1)
  sta MULB
  lda MULA
  asl
  lda MULB
  rol
  sta ozl+1
  lda #0
  rol
  sta ozh+1
  bne :+
  lda ozl+1                     ; nao desenha mais perto que ZMIN
  cmp #ZMIN
  bcs :+
  lda #ZMIN
  sta ozl+1
:
  lda #128
  sta osl+1
  lda #0
  sta osh+1
  beq @manv
@world:
  cmp #2
  bne :+
  lda nmode                     ; ja' entrou no carro
  beq @traf
: lda carx+1
  sta bx
  lda carx+2
  sta bx+1
  lda cary+1
  sta by
  lda cary+2
  sta by+1
  ldx #1
  jsr project1
  bcs @traf
@manv:
  jsr addobj
@traf:
  ldx #NT-1
@t1:
  stx ti
  lda #0
  sta tsee,x
  lda tpxl,x
  sta bx
  lda tpxh,x
  sta bx+1
  lda tpyl,x
  sta by
  lda tpyh,x
  sta by+1
  inx
  inx
  jsr project1
  bcs @t2
  lda ozh,x
  cmp #18
  bcs @t2
  jsr hidden
  bcs @t2
  jsr addobj
@t2:
  ldx ti
  dex
  bpl @t1
  ldy #0                        ; jogador antes dos carros mais perto que nao o cobrem na tela
  lda mode
  beq :+
  iny
: tya
  ldy nord
: dey
  bmi @nop
  cmp ord,y
  bne :-
  sta oldn
@up:
  dey
  bmi @nop
  sty row
  ldx ord,y
  jsr cover
  ldy row
  bcs @nop
  lda ord,y
  sta ord+1,y
  lda oldn
  sta ord,y
  bpl @up
@nop:
  lda #>oama
  sta q+1
  lda #0
  sta row
@draw:                          ; do mais perto para o mais longe
  ldy row
  cpy nord
  bcs @hide
  ldx ord,y
  cpx #0
  bne @w
  lda mode
  bne @w
  jsr player
  jsr drawdrv
  lda #0
  sta prot
  jmp @dn
@w:
  jsr heading
  jsr setview
  bcs @dn
  cpx #1
  bne :+
  jsr player
: jsr drawobj
  lda #0
  sta prot
@dn:
  inc row
  bne @draw
@hide:
  ldy oi
  cpy #$ff
  beq @two
  lda #$f0
: sta (q),y
  iny
  bne :-
@two:
  ldx rbank                     ; paginas de CHR deste buffer
  txa
  asl
  asl
  asl
  tay
  ldx #0
: lda slot,x
  sta slotb,y
  iny
  inx
  cpx #8
  bne :-
  ldx rbank
  lda bfk,x
  beq @end
  ldy #0                        ; passou de 8 numa linha: 2a pagina = jogador, os que sobraram, o resto
  lda #8
  jsr @pass
  lda #4
  jsr @pass
  lda #0
  jsr @pass
  jmp @end
@pass:
  sta t0
  ldx #0
: lda oama+2,x
  and #12
  cmp t0
  bne :+
  jsr cp4
: inx
  inx
  inx
  inx
  bne :--
  rts
@end:
  lda #0
  sta pl
  sta ph
  sta q
  rts
player:                         ; jogador sem nenhum carro na frente: tem prioridade nas 2 paginas
  lda nbox
  bne :+
  lda #8
  sta prot
: rts
hidden:                         ; C = 1: todas as colunas em volta do centro de X tem parede mais perto (ou esta' fora da tela)
  ldy ozh,x                     ; meia largura em colunas
  cpy #8
  bcc :+
  ldy #7
: lda hwid,y
  sta t1
  lda osl,x
  sta t0
  lda osh,x
  lsr
  bcs @side                     ; centro fora da tela
  bne @side
  lda t0
  ror                           ; C = 0
  lsr
  lsr
  bpl @c
@side:
  lda osh,x
  bmi :+
  lda t0                        ; a direita: 32 + ...
  lsr
  lsr
  lsr
  ora #32
  ldy osh,x
  cpy #1
  beq @c
  sec
  rts
: lda t0
  lsr
  lsr
  lsr
  ora #$e0
  ldy osh,x
  cpy #$ff
  beq @c
  sec
  rts
@c:
  sta t0
  sec
  sbc t1
  tay                           ; de t0-t1 ate' t0+t1
  lda t0
  clc
  adc t1
  sta t0
@l:
  cpy #32
  bcs @n
  lda czl,y
  cmp ozl,x
  lda czh,y
  sbc ozh,x
  bcc @n
  clc                           ; coluna livre
  rts
@n:
  iny
  tya
  sec
  sbc t0
  bmi @l
  beq @l
  sec
  rts
hwid: .byte 9,9,6,4,3,3,2,2
cp4:
  lda oama,x
  sta oamb,y
  iny
  lda oama+1,x
  sta oamb,y
  iny
  lda oama+2,x
  sta oamb,y
  iny
  lda oama+3,x
  sta oamb,y
  iny
  rts
heading:                        ; direcao do objeto X no mundo; marca o que apareceu
  cpx #1
  beq @m
  bcc @c
  lda #1
  sta tsee-2,x
  lda tth-2,x
  rts
@m:
  lda #2
  ora seen
  sta seen
  lda chh
  rts
@c:
  lda seen
  ora #1
  sta seen
  lda cang
  rts
addobj:                         ; insere X na lista, por distancia
  stx kind
  lda ozl,x
  sta zl
  lda ozh,x
  sta zh
  ldy nord
@l:
  cpy #0
  beq @put
  ldx ord-1,y
  lda zl
  cmp ozl,x
  lda zh
  sbc ozh,x
  bcs @put
  txa
  sta ord,y
  dey
  bpl @l
@put:
  lda kind
  sta ord,y
  inc nord
  rts

getpose:                        ; -> Y = pose do carro dirigido (0-2, 3-5 espelhadas)
  ldy #0
  lda spd
  cmp #12
  bcc @pose
  lda steer
  bpl :+
  eor #$ff
  clc
  adc #1
: cmp #6
  bcc @pose
  iny
  cmp #13
  bcc :+
  iny
: lda steer
  bpl @pose
  iny
  iny
  iny
@pose:
  rts
cartiles:                       ; dirigindo: o miolo do carro sao tiles de fundo, por cima do cenario ja' montado
  ldx rbank
  lda mode
  beq :+
  lda #0
  sta poseb,x
  rts
: jsr getpose
  tya
  clc
  adc #1
  sta poseb,x
  lda cbglo,y
  sta pl
  lda cbghi,y
  sta pl+1
  ldy #0
  lda (pl),y
  sta cnt
  iny
@l:
  lda (pl),y
  tax
  iny
  lda (pl),y
  sta lnt+DRVR*32,x
  iny
  cmp #CTF                      ; paleta 0, ou 3 para os tiles com vidro
  lda #CTHI
  bcc :+
  ora #$c0
: sta exb+(15+DRVR)*32,x
  dec cnt
  bne @l
  lda #0                        ; as paredes contam com pl = 0
  sta pl
  rts
drawdrv:                        ; carro dirigido: so' borda e lanternas em sprites, sempre no mesmo lugar
  jsr getpose
  sty kind
  lda carlo,y
  sta pl
  lda carhi,y
  sta pl+1
  ldy #0
  lda (pl),y
  sta cnt
  inc pl
  bne :+
  inc pl+1
:
@l:
  ldy #0
  lda (pl),y
  sta t1
  iny
  lda (pl),y
  sta m1
  iny
  lda (pl),y
  ora prot
  sta m0
  iny
  lda (pl),y
  sta t0
  jsr emit
  lda pl
  clc
  adc #4
  sta pl
  bcc :+
  inc pl+1
: dec cnt
  bne @l
  ldy kind                      ; 2 caixas (cabine e traseira) escondem o que esta' atras
  lda cbxlo,y
  sta pl
  lda cbxhi,y
  sta pl+1
  ldy #0
  ldx nbox
: lda (pl),y
  sta boxx0,x
  iny
  lda (pl),y
  sta boxx1,x
  iny
  lda (pl),y
  sta boxy0,x
  iny
  lda (pl),y
  sta boxy1,x
  iny
  inx
  cpy #8
  bne :-
  stx nbox
  rts

newbox:
  lda #255
  sta mnx
  sta mny
  lda #0
  sta mxx
  sta mxy
  rts
endbox:                         ; o miolo deste carro esconde os sprites de tras
  ldy nbox
  cpy #6
  bcs @no
  lda mxx
  sec
  sbc mnx
  cmp #24
  bcc @no
  lda mnx
  adc #3
  sta boxx0,y
  lda mxx
  sbc #3
  sta boxx1,y
  lda mny
  clc
  adc #12
  sta boxy0,y
  lda mxy
  clc
  adc #1
  sta boxy1,y
  inc nbox
@no:
  rts

emit:                           ; sprite em (t0, t1), tile m1, atributo m0
  ldx nbox
  beq @new
@b:
  dex
  lda t0
  cmp boxx0,x
  bcc @nb
  cmp boxx1,x
  bcs @nb
  lda t1
  cmp boxy0,x
  bcc @nb
  cmp boxy1,x
  bcs @nb
  rts                           ; escondido atras de outro carro
@nb:
  cpx #0
  bne @b
@new:
  lda t0
  cmp mnx
  bcs :+
  sta mnx
: cmp mxx
  bcc :+
  sta mxx
: lda t1
  cmp mny
  bcs :+
  sta mny
: cmp mxy
  bcc :+
  sta mxy
:
  tax
  .repeat 16, I
  inc lcnt+I,x
  .endrepeat
  lda #8
  .repeat 4, I
  cmp lcnt+4*I,x
  bcc @flag
  .endrepeat
  cmp lcnt+15,x
  bcs @put
@flag:                          ; passou de 8 na linha: alterna, e na 2a pagina este vai na frente
  lda m0
  ora #4
  sta m0
  ldx rbank
  lda #1
  sta bfk,x
@put:
  ldy oi
  cpy #$ff
  beq @full
  lda t1
  sta (q),y
  iny
  lda m1
  sta (q),y
  iny
  lda m0
  sta (q),y
  iny
  lda t0
  sta (q),y
  iny
  bne :+
  dey                           ; 64 sprites: cheio
: sty oi
@full:
  rts

drawobj:                        ; X = objeto
  stx kind
  jsr newbox
  ldx kind
  ldy ovw,x
  lda $8000,y
  sta pl
  lda $8100,y
  sta pl+1
  lda $8200,y
  sta cnt
  lda $8400,y
  sta tile_
  lda $8700,y
  sta oox
  lda $8800,y
  clc
  adc ody,x
  sta ooy
  bcc :+
  ldy ody,x                     ; passou de 255 para baixo: fora da tela
  bmi :+
  rts
:
  cpx #2                        ; tabela de linhas e atributos: vermelho, personagem, taxi, prata
  bcc :+
  txa
  and #1
  ora #2
  tax
: lda ytlo,x
  sta np_
  lda ythi,x
  sta np_+1
@rec:
  ldx kind
  ldy #0
  lda (pl),y
  and #$0f
  asl
  asl
  asl
  adc oox
  ldy omir,x
  beq @x
  eor #$ff                      ; espelhado: -x - 8
  sec
  sbc #7
@x:
  sta t0
  asl
  lda #0
  bcc :+
  lda #$ff
: sta t1
  lda t0
  clc
  adc osl,x
  sta t0
  lda t1
  adc osh,x
  bne @skip
  lda t0                        ; parede na frente desta coluna?
  lsr
  lsr
  lsr
  tay
  lda czl,y
  cmp ozl,x
  lda czh,y
  sbc ozh,x
  bcc @skip
  ldy #0
  lda (pl),y
  lsr
  lsr
  lsr
  lsr
  tay
  lda (np_),y                   ; linha
  clc
  adc ooy
  bcs @skip
  cmp #$ef
  bcs @skip
  sta t1
  tya
  ora #16
  tay
  lda (np_),y                   ; atributo
  ora omir,x
  ora prot
  sta m0
  lda tile_                     ; tile = posicao da pagina + indice
  cmp #32
  bcs :+
  ldy osa,x
  bpl :++
: ldy osb,x
: and #31
  asl
  ora slotil,y
  sta m1
  jsr emit
@skip:
  inc pl
  bne :+
  inc pl+1
: inc tile_
  dec cnt
  beq *+5
  jmp @rec
  lda kind
  cmp #1
  beq :+
  jmp endbox
: rts
ytlo: .byte <yt0,<yt1,<yt2,<yt3
ythi: .byte >yt0,>yt1,>yt2,>yt3

; ------------------------------------------------------------------- transito ---
; Cada carro segue: reta ate' o cruzamento ttx (tdl/tdh = distancia ao centro) e nele vai reto ou faz um arco.
; So' um carro por vez reserva cada cruzamento.  Freiam para quem estiver na frente.
tinit:
  lda #$5a
  sta rnd
  ldx #NT-1
@l:
  stx ti
  lda tit,x
  sta ttx,x
  lda tid,x
  sta tdir,x
  lda tih,x
  sta tdh,x
  lda tiv,x
  sta tv,x
  lda #$ff
  sta tlk,x
  jsr choose
  jsr tplace
  ldx ti
  dex
  bpl @l
  rts
choose:                         ; sorteia o que fazer no proximo cruzamento, sem sair da cidade
  lda rnd
  asl
  bcc :+
  eor #$1d
: eor vbl
  bne :+
  lda #$a7
: sta rnd
  and #3
  cmp #3
  bne @try
  lda #0
@try:
  sta tact,x
  tay
  lda tdir,x
  clc
  adc turn,y
  and #3
  sta t0
  lda ttx,x
  asl
  asl
  ora t0
  tay
  lda okd,y
  bne @ok
  ldy tact,x
  iny
  cpy #3
  bcc :+
  ldy #0
: tya
  bpl @try
@ok:
  rts
turn:  .byte 0,1,3
tdelta: .byte 1,3,<(-1),<(-3)
arclen: .byte 0,1,2             ; comprimento do arco em celulas

traffic:
  ldx #NT-1
@car:
  stx ti
  lda tblk,x
  sta blk
  txa
  eor frames
  lsr
  bcc :+
  jmp @speed
:
  lda #0
  sta blk
@others:                        ; --- outro carro na frente, na mesma faixa
  lda #<450
  sta flim
  lda #>450
  sta flim+1
  lda #112
  sta llim
  ldy #NT-1
@o:
  cpy ti
  beq @on
  lda tpxh,y
  sec
  sbc tpxh,x
  clc
  adc #2
  cmp #5
  bcs @on
  lda tpyh,y
  sec
  sbc tpyh,x
  clc
  adc #2
  cmp #5
  bcs @on
  lda tpxl,y
  sta bx
  lda tpxh,y
  sta bx+1
  lda tpyl,y
  sta by
  lda tpyh,y
  sta by+1
  jsr ahead
  bcc @on
  inc blk
  bne @lk
@on:
  dey
  bpl @o
@lk:
  ; --- cruzamento: reserva ou espera (so' o 1o da fila reserva)
  lda blk
  bne @me
  lda tarc,x
  bne @me
  lda tdh,x
  cmp #4
  bcs @me
  lda ttx,x
  cmp tlk,x
  beq @me
  tay
  lda lock,y
  bne :+
  lda #1
  sta lock,y
  tya
  sta tlk,x
  bpl @me
: lda tdh,x
  cmp #3
  bcs @me
  inc blk
@me:                            ; --- jogador (para antes da camera) e carro estacionado
  lda carx+1
  sta bx
  lda carx+2
  sta bx+1
  lda cary+1
  sta by
  lda cary+2
  sta by+1
  lda #<740
  sta flim
  lda #>740
  sta flim+1
  lda #126
  sta llim
  jsr ahead
  bcs @wait
  lda mode
  beq @free
  ldy #3
: lda pkx,y
  sta bx,y
  dey
  bpl :-
  lda #<440
  sta flim
  lda #>440
  sta flim+1
  lda #108
  sta llim
  jsr ahead
  bcc @free
  lda twt,x                     ; preso atras do carro largado na faixa: da' meia-volta se ninguem ve
  cmp #60
  bcc @wait
  jsr uturn
  jmp @free
@wait:
  inc blk
  lda tv,x
  bne @speed
  inc twt,x
  lda twt,x
  cmp #28
  bne @speed
  lda tsee,x                    ; buzina
  beq @speed
  lda #$9a
  sta $4004
  lda #$08
  sta $4005
  lda #$17
  sta $4006
  lda #$21
  sta $4007
  bne @speed
@free:
  lda blk
  bne @speed
  sta twt,x
@speed:
  lda blk
  sta tblk,x
  lda tt
  asl
  sta t0
  lda blk
  bne @brk
  lda tv,x
  clc
  adc t0
  cmp tiv,x
  bcc :+
  lda tiv,x
  bne :+
@brk:
  asl t0
  asl t0
  lda tv,x
  sec
  sbc t0
  bcs :+
  lda #0
: sta tv,x
  sta MULA                      ; passo = v * tt / 16, em 1/256 celula
  lda tt
  sta MULB
  lda MULB
  sta t1
  lda MULA
  lsr t1
  ror
  lsr t1
  ror
  lsr t1
  ror
  lsr t1
  ror
  sta t0
  lda tarc,x
  beq @str
  lda tdl,x                     ; na curva
  clc
  adc t0
  sta tdl,x
  bcc :+
  inc tdh,x
: ldy tact,x
  lda tdh,x
  cmp arclen,y
  bcs *+5
  jmp @place
  lda #0                        ; fim da curva: distancia ao proximo = 10 - saida - sobra
  sec
  sbc evl,y
  sta t0
  lda #10
  sbc evh,y
  sta t1
  lda t0
  sec
  sbc tdl,x
  sta tdl,x
  lda t1
  sbc #0
  sta tdh,x
  lda tdir,x
  clc
  adc turn,y
  and #3
  sta tdir,x
  lda #0
  sta tarc,x
  jsr next
  jmp @place
@str:
  lda tdl,x
  sec
  sbc t0
  sta tdl,x
  bcs :+
  dec tdh,x
: lda tdh,x
  bmi @event
  cmp #8                        ; ja' longe do cruzamento anterior: libera
  bcs @place
  lda tlk,x
  bmi :+
  cmp ttx,x
  beq :+
  tay
  lda #0
  sta lock,y
  lda #$ff
  sta tlk,x
: ldy tact,x
  lda evl,y
  cmp tdl,x
  lda evh,y
  sbc tdh,x
  bcc @place                    ; ainda nao chegou
@event:
  ldy tact,x
  bne @arc
  lda tdh,x                     ; reto
  clc
  adc #10
  sta tdh,x
  jsr next
  jmp @place
@arc:
  lda evl,y
  sec
  sbc tdl,x
  sta tdl,x
  lda #0
  sta tdh,x
  inc tarc,x
@place:
  jsr tplace
  ldx ti
  dex
  bmi :+
  jmp @car
: rts
next:                           ; proximo cruzamento na direcao atual
  ldy tdir,x
  lda ttx,x
  clc
  adc tdelta,y
  sta ttx,x
  jmp choose
uturn:
  lda tsee,x
  bne @no
  lda tdh,x
  cmp #7
  bcs @no
  cmp #3
  bcc @no
  lda tlk,x
  bmi :+
  tay
  lda #0
  sta lock,y
  lda #$ff
  sta tlk,x
: lda tdir,x
  eor #2
  sta tdir,x
  lda #0
  sec
  sbc tdl,x
  sta tdl,x
  lda #10
  sbc tdh,x
  sta tdh,x
  jsr next
  lda #0
  sta twt,x
@no:
  rts

ahead:                          ; (bx, by) esta' ate' flim na frente do carro X e a menos de llim do eixo? C = 1: sim.  Preserva X, Y
  lda tdir,x
  lsr
  bcs @v
  lda by                        ; anda em x: lateral = y
  sec
  sbc tpyl,x
  sta t0
  lda by+1
  sbc tpyh,x
  jsr @lat
  bcs @no
  lda bx
  sbc tpxl,x                    ; C = 0: 1 a menos, tanto faz
  sta t0
  lda bx+1
  sbc tpxh,x
  jmp @f
@v:
  lda bx
  sec
  sbc tpxl,x
  sta t0
  lda bx+1
  sbc tpxh,x
  jsr @lat
  bcs @no
  lda by
  sbc tpyl,x
  sta t0
  lda by+1
  sbc tpyh,x
@f:
  sta t1
  lda tdir,x
  and #2
  beq :+
  lda #0
  sec
  sbc t0
  sta t0
  lda #0
  sbc t1
  sta t1
: lda t1
  bmi @no
  ora t0
  beq @no
  lda t0
  cmp flim
  lda t1
  sbc flim+1
  bcs @no
  sec
  rts
@no:
  clc
  rts
@lat:                           ; C = 1: fora da faixa
  beq @p
  cmp #$ff
  bne @out
  lda t0
  eor #$ff
  cmp llim
  rts
@p:
  lda t0
  cmp llim
  rts
@out:
  sec
  rts

tplace:                         ; posicao e angulo a partir do estado
  lda tarc,x
  bne @arc
  lda #0
  sec
  sbc tdl,x
  sta m0
  lda #0
  sbc tdh,x
  sta m1
  lda #128
  sta acc
  lda #0
  sta acc+1
  lda tdir,x
  lsr
  ror
  ror
  sta tth,x
  jmp @rot
@arc:
  lda tdh,x                     ; indice = percurso / 8
  lsr
  lda tdl,x
  ror
  lsr
  lsr
  tay
  lda tact,x
  lsr
  bcc @left
  tya
  asl
  sta t0
  jmp @ang
@left:
  sty t0
  lda #0
  sec
  sbc t0
  sta t0
  tya
  clc
  adc #32
  tay
@ang:
  lda tdir,x
  lsr
  ror
  ror
  clc
  adc t0
  sta tth,x
  lda arcal,y
  sta m0
  lda arcah,y
  sta m1
  lda arcbl,y
  sta acc
  lda arcbh,y
  sta acc+1
@rot:                           ; leste (a, b); sul (-b, a); oeste (-a, -b); norte (b, -a)
  lda tdir,x
  lsr
  bcs @odd
  lsr
  bcc @set
  jsr nega
  jsr negb
  jmp @set
@odd:
  lsr
  bcs @north
  jsr negb
  jmp @swap
@north:
  jsr nega
@swap:
  ldy m0
  lda acc
  sta m0
  sty acc
  ldy m1
  lda acc+1
  sta m1
  sty acc+1
@set:
  ldy ttx,x
  lda m0
  sta tpxl,x
  lda m1
  clc
  adc crx,y
  sta tpxh,x
  lda acc
  sta tpyl,x
  lda acc+1
  clc
  adc cry,y
  sta tpyh,x
  rts
nega:
  lda #0
  sec
  sbc m0
  sta m0
  lda #0
  sbc m1
  sta m1
  rts
negb:
  lda #0
  sec
  sbc acc
  sta acc
  lda #0
  sbc acc+1
  sta acc+1
  rts

; ncar encosta num carro do transito?  C = 1: sim (a nao ser que esteja se afastando)
thit:
  ldx #NT-1
@l:
  stx ti
  lda tpxl,x
  sta bx
  lda tpxh,x
  sta bx+1
  lda ncar+2                    ; longe?
  sec
  sbc tpxh,x
  adc #1
  cmp #4
  bcc *+5
  jmp @n
  lda tpyl,x
  sta by
  lda tpyh,x
  sta by+1
  lda ncar+5
  sec
  sbc tpyh,x
  adc #1
  cmp #4
  bcc *+5
  jmp @n
  lda tth,x                     ; eixo x
  ldy angle
  jsr half
  sta llim
  lda ncar+1
  sec
  sbc bx
  sta t0
  lda ncar+2
  sbc bx+1
  jsr absa
  cpx #0
  beq *+5
  jmp @n
  cmp llim
  bcc *+5
  jmp @n
  ldx ti
  lda angle
  sec
  sbc #64
  tay
  lda tth,x
  sec
  sbc #64
  jsr half
  sta llim
  lda ncar+4
  sec
  sbc by
  sta t0
  lda ncar+5
  sbc by+1
  jsr absa
  cpx #0
  bne @n
  cmp llim
  bcs @n
  ldx #1                        ; encostou: so' pode se afastar
: lda carx+1,x
  sta m0save,x
  lda cary+1,x
  sta m0save+2,x
  dex
  bpl :-
  lda m0save
  sec
  sbc bx
  sta t0
  lda m0save+1
  sbc bx+1
  jsr absa
  sta sl
  stx sh
  lda m0save+2
  sec
  sbc by
  sta t0
  lda m0save+3
  sbc by+1
  jsr absa
  clc
  adc sl
  sta sl
  txa
  adc sh
  sta sh
  lda ncar+1
  sec
  sbc bx
  sta t0
  lda ncar+2
  sbc bx+1
  jsr absa
  sta m0
  stx m1
  lda ncar+4
  sec
  sbc by
  sta t0
  lda ncar+5
  sbc by+1
  jsr absa
  clc
  adc m0
  sta m0
  txa
  adc m1
  sta m1
  lda sl
  cmp m0
  lda sh
  sbc m1
  bcs @hit                      ; antiga >= nova: aproximando (ou parado)
@n:
  ldx ti
  dex
  bmi :+
  jmp @l
: clc
  rts
@hit:
  sec
  rts
half:                           ; meia largura somada no eixo: carro do transito (angulo A) + jogador (angulo Y)
  sty ysave
  jsr @one
  sta t1
  lda mode
  beq :+
  lda t1
  clc
  adc #36
  rts
: lda ysave
  jsr @one
  clc
  adc t1
  rts
@one:
  tay
  lda cosm,y
  sta MULA
  lda #43
  sta MULB
  lda MULB
  clc
  adc #59
  rts

mapat:                          ; preserva X e Y
  sty ysave
  sta mp+1
  asl
  asl
  asl
  asl
  asl
  ora t1
  tay
  lda mp+1
  lsr
  lsr
  lsr
  ora #>xmap
  sta mp+1
  lda (mp),y
  php
  ldy ysave
  plp
  rts

readjoy:
  lda #1
  sta $4016
  sta joy
  lsr
  sta $4016
: lda $4016
  and #3
  cmp #1
  rol joy
  bcc :-
  rts


; =================================================================== banco B_Y ===
; Raios, projecao, bordas e linhas da rua: rodam em $C000, com as tabelas em $8000 e $A000.
.segment "YCODE"
.include "linhas.inc"
dfl = fl                        ; nomes locais para variaveis que so' o chao de longe usa
; ---------------------------------------------------------------------- raios ---
rays:
  lda #B_DLF                    ; [ang & 127] passo, byte do meio; [128 + ang & 127] byte de baixo
  sta $5114
  lda #B_DH
  sta $5115
  lda angle
  and #$7f
  sta a7
  lda angv
  and #$7f
  sta v7
  lda posx+1
  eor #$ff
  sta fxp
  lda posy+1
  eor #$ff
  sta fyp
  lda posy+2
  lsr
  lsr
  lsr
  ora #>xmap
  sta cellh
  lda posy+2
  asl
  asl
  asl
  asl
  asl
  ora posx+2
  sta cell
  ldx #0
  stx pl
  stx ph
  stx mp
@col:
  lda cellh
  sta mp+1
  txa
  ora #$80
  sta pl+1
  ora #$20
  sta ph+1
  ldy a7
  lda (pl),y
  sta dxl
  ldy angle
  lda (ph),y
  sta csx,x
  bmi @xneg
  sta dxh
  lda #1
  sta stepx
  lda fxp
  jmp @x1
@xneg:
  and #$7f
  sta dxh
  lda #$ff
  sta stepx
  lda posx+1
@x1:
  sta MULA                      ; distancia ate' a 1a linha da grade = fracao * passo
  lda dxl
  sta MULB
  ldy MULB
  lda dxh
  sta MULB
  tya
  clc
  adc MULA
  sta sxl
  lda MULB
  adc #0
  sta sxh
  ldy v7
  lda (pl),y
  sta dyl
  ldy angv
  lda (ph),y
  sta csy,x
  bmi @yneg
  sta dyh
  lda #32
  sta stepy
  lda #0
  sta stepyh
  lda fyp
  jmp @y1
@yneg:
  and #$7f
  sta dyh
  lda #<(-32)
  sta stepy
  lda #$ff
  sta stepyh
  lda posy+1
@y1:
  sta MULA
  lda dyl
  sta MULB
  ldy MULB
  lda dyh
  sta MULB
  tya
  clc
  adc MULA
  sta syl
  lda MULB
  adc #0
  sta syh
  ldy cell
@walk:
  lda sxl
  cmp syl
  lda sxh
  sbc syh
  bcs @ystep
  tya
  clc
  adc stepx
  tay
  lda (mp),y
  bmi @hitx
  clc
  lda sxl
  adc dxl
  sta sxl
  lda sxh
  adc dxh
  sta sxh
  jmp @walk
@ystep:
  tya
  clc
  adc stepy
  tay
  lda mp+1
  adc stepyh
  sta mp+1
  lda (mp),y
  bmi @hity
  clc
  lda syl
  adc dyl
  sta syl
  lda syh
  adc dyh
  sta syh
  jmp @walk
@hitx:                          ; distancia exata: (parede - camera) * passo, com o passo em 24 bits
  sta colv,x
  tya
  and #31
  sta t1
  lda csx,x
  bmi :+
  sec
  lda #0
  sbc posx+1
  sta sl
  lda t1
  sbc posx+2
  jmp :++
: clc
  lda posx+1
  sta sl
  lda posx+2
  sbc t1
: sta sh
  lda dxl
  sta rl
  lda dxh
  sta rh
  lda a7
  ldy #0
  beq @dist
@hity:
  sta colv,x
  lda mp+1
  and #3
  sta t1
  tya
  asl
  rol t1
  asl
  rol t1
  asl
  rol t1
  lda csy,x
  bmi :+
  sec
  lda #0
  sbc posy+1
  sta sl
  lda t1
  sbc posy+2
  jmp :++
: clc
  lda posy+1
  sta sl
  lda posy+2
  sbc t1
: sta sh
  lda dyl
  sta rl
  lda dyh
  sta rh
  lda v7
  ldy #$40
@dist:
  ora #$80
  sta t0
  tya
  sta colax,x
  ldy t0
  lda sh
  sta MULA
  lda rl
  sta MULB
  lda MULA
  sta zl
  lda MULB
  sta zh
  lda rh
  sta MULB
  lda MULA
  clc
  adc zh
  sta zh
  lda (pl),y
  sta MULB
  lda MULB
  sec
  adc zl
  sta zl
  bcc :+
  inc zh
: lda sl
  sta MULA
  lda rh
  sta MULB
  lda MULA
  clc
  adc zl
  sta zl
  lda MULB
  adc zh
  sta zh
  lda rl
  sta MULB
  lda MULB
  clc
  adc zl
  sta czl,x
  lda zh
  adc #0
  sta czh,x
  ldy #0
  lda colv,x
  cmp #$ff
  bne :+
  iny
: tya
  sta colsky,x
  inx
  cpx #32
  beq :+
  jmp @col
: rts
; ------------------------------------------------------------------ projecao ---
project:
  lda #0
  sta p
  sta q
  sta pl
  ldx #0
@col:
  lda colsky,x
  eor #1
  sta colw,x
  bne :+
  lda #0
  sta coln,x
  sta colm,x
  jmp @next
: txa
  ora #$80
  sta pl+1
  lda #B_R                      ; [ang & 127] byte de baixo, [128 + ...] de cima
  sta $5114
  ldy a7                        ; face y: posicao = posx + z*rx
  lda colax,x
  bne :+
  ldy v7                        ; face x: posicao = posy + z*ry
: lda (pl),y
  sta rl
  tya
  ora #$80
  tay
  lda (pl),y
  sta rh
  lda czh,x
  sta zh
  sta MULA
  lda rl
  sta MULB
  lda MULA
  sta t0
  lda MULB
  sta t1
  lda rh
  sta MULB
  lda MULA
  clc
  adc t1
  sta t1
  lda czl,x
  sta zl
  sta MULA
  lda MULA
  clc
  adc t0
  sta t0
  lda MULB
  adc t1
  sta t1
  lda rl
  sta MULB
  lda MULB
  clc
  adc t0
  sta t0
  lda t1
  adc #0
  asl t0
  rol
  sta t0                        ; fracao de z*r
  lda colax,x
  bne @facey
  ldy angle
  sty ai
  lda csy,x
  bmi :+
  lda posy+1
  clc
  adc t0
  jmp @xflip
: lda posy+1
  sec
  sbc t0
@xflip:
  ldy csx,x
  sty sh
  bpl @ustore
  eor #$ff
  jmp @ustore
@facey:
  ldy angv
  sty ai
  lda csx,x
  bmi :+
  lda posx+1
  clc
  adc t0
  jmp @yflip
: lda posx+1
  sec
  sbc t0
@yflip:
  ldy csy,x
  sty sh
  bmi @ustore
  eor #$ff
@ustore:
  sta colru,x
  ldy #0                        ; z = m * 2^k
  lda zh
  beq :++
: lsr zh
  ror zl
  iny
  lda zh
  bne :-
  cpy #6
  bcc :+
  ldy #5
  lda #255
  sta zl
: sty t1
  ldy zl
  lda loga,y
  ldy t1
  sec
  sbc m34,y
  bcs :+
  lda #0
: sta lv                        ; altura em log: metade de cima
  lda #B_LN
  sta $5114
  tya
  clc
  adc #$9a
  sta q+1
  ldy zl
  lda (q),y
  sta sl                        ; altura da base: metade de baixo
  lda #B_S                      ; inclinacao depende so' da coluna e do angulo
  sta $5114
  lda ai
  and #$7f
  tay
  lda (pl),y
  sta t0
  tya
  ora #$80
  tay
  lda (pl),y
  sta rl                        ; compressao: 1/|r| em log
  lda ai                        ; sinal: negativo se sen e direcao tem o mesmo sinal
  eor sh
  bmi :+
  lda t0
  clc
  adc #12
  sta t0
: ldy t0
  lda setl,y
  sta colpb,x
  lda setu,y
  sta colpt,x
  tya
  lsr
  sta t1
  clc
  adc #B_VL
  sta colvb,x
  sta $5114
  lda colv,x
  and #4                        ; variante de altura do predio
  beq :+
  lda #12
: clc
  adc #B_VU
  adc t1
  sta colvt,x
  sta $5115
  tya                           ; pagina = (s & 1) * 16 + altura >> 4; indice = (altura & 15) * 16
  and #1
  asl
  asl
  asl
  asl
  ora #$80
  sta t1
  lda sl
  lsr
  lsr
  lsr
  lsr
  ora t1
  sta colvp,x
  sta p+1
  lda sl
  asl
  asl
  asl
  asl
  sta colvl,x
  ora #15
  tay
  lda (p),y
  sta coln,x
  lda lv
  lsr
  lsr
  lsr
  lsr
  ora t1
  ora #$20
  sta colup,x
  sta p+1
  lda lv
  asl
  asl
  asl
  asl
  sta colul,x
  ora #15
  tay
  lda (p),y
  sta colm,x
  lda lv                        ; compressao horizontal = z / (f |r|)
  eor #$ff
  clc
  adc rl
  tay
  bcs :+
  lda dtab,y
  bcc @d1
: lda dtab+256,y
@d1:
  sta q+1
  and #$1f
  sta cold,x
  lda #B_UL
  sta $5114
  ldy colru,x
  lda (q),y
  sta colu,x
  ldy t0
  lda ulb,y
  sta $5114
  ldy colru,x
  lda (q),y
  sta coluu,x
  lda colax,x
  bne :+
  lda colv,x                    ; faces leste/oeste: bits 3-4
  asl
  asl
  asl
  jmp @palm
: lda colv,x
  lsr
  ror
  ror
@palm:
  and #$c0
  sta colpal,x
@next:
  inx
  cpx #32
  beq :+
  jmp @col
: lda #0
  sta q
  rts
; borda do predio contra o ceu, com precisao de pixel: k = px do centro da coluna ate' a quina
edges:
  ldx #0
@col:
  lda colsky,x
  beq :+
  jmp @next
: cpx #31
  beq @left
  lda colsky+1,x
  beq @left
  lda colru,x
  eor #$ff
  jsr edgek
  bcs :+
  adc #CUT0+4                   ; k < 4: corta esta coluna
  sta colu,x
  sta coluu,x
  bne @left
: beq @left
  sbc #4                        ; k > 4: a parede invade a coluna vizinha
  cmp #8
  bcc :+
  lda #7
  clc
: adc #CUT0
  pha
  txa
  tay
  iny
  jsr copycol
  pla
  sta colu,y
  sta coluu,y
@left:
  cpx #0
  beq @next
  lda colsky-1,x
  beq @next
  lda colru,x
  jsr edgek
  bcs :+
  sta t0
  lda #CUT0+11
  sec
  sbc t0
  sta colu,x
  sta coluu,x
  bne @next
: beq @next
  sbc #4
  cmp #8
  bcc :+
  lda #7
: sta t0
  lda #CUT0+15
  sec
  sbc t0
  pha
  txa
  tay
  dey
  jsr copycol
  pla
  sta colu,y
  sta coluu,y
@next:
  inx
  cpx #32
  beq :+
  jmp @col
: rts
edgek:                          ; A = distancia (1/256 celula) -> A = min(k, 15), comparado com 4
  sta MULA
  ldy cold,x
  lda invd,y
  sta MULB
  lda MULB
  beq :+
  lda #15
  bne :++
: lda MULA
  lsr
  lsr
  lsr
  lsr
: cmp #4
  rts
copycol:                        ; coluna X -> Y (menos colu e coluu)
  .repeat 11, I
  lda .ident(.concat("cc", .string(I))),x
  sta .ident(.concat("cc", .string(I))),y
  .endrepeat
  lda #1
  sta colw,y
  rts
cc0 = colpal
cc1 = colvb
cc2 = colvt
cc3 = colvp
cc4 = colvl
cc5 = colpb
cc6 = colpt
cc7 = coln
cc8 = colm
cc9 = colul
cc10 = colup


; ------------------------------------------------------------- linhas da rua ---
; Meio-fio e faixa das linhas de tiles 4-14 sao retas na tela.  Cada reta e' percorrida de coluna em coluna
; (deitada) ou de linha em linha (em pe'); a posicao dentro do tile (1/4 px) e a inclinacao escolhem o desenho.
; Depois, de baixo para cima, cada tile vazio vira rua ou calcada e onde duas retas se cruzam entra uma quina.
LNP = $8000                     ; paginas do banco B_LN
c0m = $7900                     ; camadas: o que cada eixo desenhou no tile (mesmo deslocamento de lnt)
c1m = $7b00
v0_ = sxl                       ; reta: posicao v (24 bits) e passo st
v1_ = sxh
v2_ = syl
s0_ = dxl
s1_ = dxh
s2_ = dyl
adl = stepx
adh = stepy
dsg = stepyh
d0l = fxp
d0h = fyp
cc_ = cell
kk_ = cellh
e_  = ysave                     ; 15 = deitada, 0 = em pe'
rx  = grp
rt  = row
ro  = cnt
o1  = grpn
a1_ = axis
zc  = fl
zlo = fm
zex = fh
m0_ = ty
la_ = dh
chaol:
  lda #B_LN
  sta $5114
  lda #0
  sta mp
  sta axs
  lda angle                     ; setor da camera: qual eixo e' a camada 0
  clc
  adc #32
  and #64
  sta fsw
  ldx #0
  lda fsw
  beq :+
  ldx #3
: jsr eixo
  lda #$80
  sta axs
  ldx #3
  lda fsw
  beq :+
  ldx #0
: jsr eixo
  jmp junta
eixo:
  ldy angle
  cpx #0
  beq :+
  ldy angv
: sty ai
  ldy posx+2,x
  lda ctr,y
  sta cc_
  sec                           ; d0 = centro da rua mais perto - camera
  lda #0
  sbc posx+1,x
  sta d0l
  lda cc_
  sbc posx+2,x
  sta d0h
  lda posx+1,x                  ; borda de baixo da tela: rua ou calcada, por coluna
  sta t0
  lda posx+2,x
  .repeat 4
  asl t0
  rol
  .endrepeat
  sta t1
  lda cc_
  asl
  asl
  asl
  asl
  eor #$ff
  sec
  adc t1
  sta t1
  ldy ai
  lda LNP+$a00,y
  clc
  adc t0
  sta t0
  lda LNP+$b00,y
  adc t1
  clc
  adc #$10
  sta t1
  ldx #0
  bit axs
  bpl :+
  ldx #32
: lda #32
  sta cnt
@st:
  lda t1
  cmp #$20
  lda #0
  bcs :+
  lda #$80
: sta acode,x
  lda t0
  clc
  adc LNP+$c00,y
  sta t0
  lda t1
  adc LNP+$d00,y
  sta t1
  inx
  dec cnt
  bne @st
  lda #0
  sta kk_
@k:
  jsr linha
  inc kk_
  lda kk_
  cmp #3
  bne @k
  rts
kadd: .byte 0, $ff, 1
linha:                          ; uma reta: kk_ 0 = faixa, 1 = meio-fio de antes, 2 = de depois
  ldy kk_
  lda d0h
  clc
  adc kadd,y
  sta dsg
  bmi :+
  sta adh
  lda d0l
  sta adl
  jmp @abs
: sec
  lda #0
  sbc d0l
  sta adl
  lda #0
  sbc dsg
  sta adh
@abs:
  lda adh
  cmp #4
  bcc :+
  rts
: ldy ai
  cmp #0
  bne @deit
  lda LNP+$500,y
  beq :+
  cmp adl
  bcc :+
  jmp @pe
: lda adl
  cmp #96
  bcs @deit
  rts
@deit:                          ; deitada: v = C1 / d, passo = C2 / d
  lda #15
  sta e_
  lda adh
  ora #$90
  sta mp+1
  ldy adl
  lda (mp),y
  sta rl
  lda mp+1
  clc
  adc #4
  sta mp+1
  lda (mp),y
  sta rh
  ldy ai
  lda LNP,y
  sta sl
  lda LNP+$100,y
  sta sh
  jsr mul16
  lda #0
  sta v0_
  lda t1
  sta v1_
  lda m0_
  sta v2_
  ldy ai
  lda LNP+$400,y
  eor dsg
  bpl :+
  sec
  lda #0
  sbc v1_
  sta v1_
  lda #0
  sbc v2_
  sta v2_
: lda LNP+$200,y
  sta sl
  lda LNP+$300,y
  sta sh
  jsr mul16
  lda t0
  sta s0_
  lda t1
  sta s1_
  lda m0_
  sta s2_
  ldy ai
  lda LNP+$400,y
  asl
  eor dsg
  bpl :+
  jsr negst
: lda adh                       ; largura da faixa: log da distancia
  sta t0
  lda adl
  lsr t0
  ror
  lsr t0
  ror
  tay
  lda LNP+$f00,y
  sta la_
  jmp @inc
@pe:                            ; em pe': v = XV + (t + .5) * passo, passo = KQ * d
  lda #0
  sta e_
  lda adl
  sta MULA
  lda LNP+$800,y
  sta MULB
  lda MULA
  sta s0_
  lda MULB
  sta s1_
  lda LNP+$900,y
  and #$7f
  sta MULB
  lda MULA
  clc
  adc s1_
  sta s1_
  lda MULB
  adc #0
  sta s2_
  lda LNP+$900,y
  eor dsg
  bpl :+
  jsr negst
: ldy ai
  lda LNP+$e00,y
  sta la_
  lda s2_                       ; passo / 2
  cmp #$80
  ror
  sta v2_
  lda s1_
  ror
  sta v1_
  lda s0_
  ror
  sta v0_
  lda s0_                       ; + 4 passos
  sta t0
  lda s1_
  sta t1
  lda s2_
  asl t0
  rol t1
  rol
  asl t0
  rol t1
  rol
  sta m0_
  lda t0
  clc
  adc v0_
  sta v0_
  lda t1
  adc v1_
  sta v1_
  lda m0_
  adc v2_
  sta v2_
  lda v1_
  clc
  adc LNP+$600,y
  sta v1_
  lda v2_
  adc LNP+$700,y
  sta v2_
@inc:                           ; inclinacao em 64 passos
  lda s2_
  clc
  adc #2
  bpl :+
  lda #0
  beq @sl
: cmp #4
  bcc :+
  lda #63
  bne @sl
: sta t0
  lda s1_
  lsr t0
  ror
  lsr t0
  ror
  lsr
  lsr
@sl:
  tay
  lda kk_
  bne @fio
  lda LNP+$1940,y               ; faixa: por linha de tiles, a pagina da largura
  clc
  adc e_
  tay
  lda txb,y
  sta $5115
  lda txp,y
  sta t1
  ldx #14
: lda LNP+$1980,x
  clc
  adc la_
  tay
  lda LNP+$1800,y
  tay
  lsr
  clc
  adc t1
  sta vc,x
  tya
  lsr
  lda #0
  ror
  sta vd,x
  dex
  cpx #4
  bcs :-
  bcc @corre
@fio:
  lda LNP+$1900,y
  sta t0
  ldy ai
  ldx e_
  beq :+
  lda dsg                       ; deitada: rua embaixo se d < 0 no de antes, d > 0 no de depois
  jmp :++
: lda LNP+$400,y                ; em pe': sinal do seno (bit 5)
  asl
  asl
: and #$80                      ; bit 7 = 1 combina com kk_ = 1
  ldx kk_
  cpx #1
  beq :+
  eor #$80
: asl
  lda #0
  rol
  ldx e_
  beq :+
  ora #2
: tax
  lda tbb,x
  clc
  adc t0
  tay
  lsr
  lsr
  lsr
  lsr
  lsr
  clc
  adc #B_TB
  sta $5115
  tya
  and #31
  ora #$a0
  sta mp+1
@corre:
  lda e_
  beq @cpe
  lda #0
  sta rx
@qd:                            ; deitada: colunas 0-31
  lda v2_
  cmp #6
  bcc @sd
  cmp #32
  bcs @sd
  lsr
  sta a1_
  tax
  lda v1_
  ror
  lsr
  lsr
  lsr
  ldy kk_
  bne @fd
  lsr
  clc
  adc #24
  sta o1
  jsr regx
  ldx a1_
  dex
  lda o1
  clc
  adc #16
  jsr regx
  ldx a1_
  inx
  lda o1
  sec
  sbc #16
  jsr regx
  jmp @sd
@fd:
  clc
  adc #16
  sta o1
  jsr regb
  ldx a1_
  lda o1
  cmp #32
  bcs :+
  dex
  adc #32
  jsr regb
  jmp @sd
: inx
  sbc #32
  jsr regb
@sd:
  jsr anda
  inc rx
  lda rx
  cmp #32
  bne @qd
  rts
@cpe:
  lda #4
  sta rt
@qp:                            ; em pe': linhas de tiles 4-14
  lda v2_
  clc
  adc #2
  cmp #68
  bcs @sp
  lda v2_
  cmp #$80
  ror
  sta a1_
  sta rx
  lda v1_
  ror
  lsr
  lsr
  lsr
  ldy kk_
  bne @fp
  lsr
  clc
  adc #24
  sta o1
  jsr rpx
  ldx a1_
  dex
  stx rx
  lda o1
  clc
  adc #16
  jsr rpx
  ldx a1_
  inx
  stx rx
  lda o1
  sec
  sbc #16
  jsr rpx
  jmp @sp
@fp:
  clc
  adc #16
  sta o1
  jsr rpb
  ldx a1_
  lda o1
  cmp #32
  bcs :+
  dex
  stx rx
  adc #32
  jsr rpb
  jmp @sp
: inx
  stx rx
  sbc #32
  jsr rpb
@sp:
  jsr anda
  inc rt
  lda rt
  cmp #15
  bne @qp
  rts
anda:
  lda v0_
  clc
  adc s0_
  sta v0_
  lda v1_
  adc s1_
  sta v1_
  lda v2_
  adc s2_
  sta v2_
  rts
negst:
  sec
  lda #0
  sbc s0_
  sta s0_
  lda #0
  sbc s1_
  sta s1_
  lda #0
  sbc s2_
  sta s2_
  rts
mul16:                          ; sh:sl * rh:rl -> bytes 1, 2 e 3 em t0, t1, m0_
  lda sl
  sta MULA
  lda rl
  sta MULB
  lda MULB
  sta t0
  lda rh
  sta MULB
  lda MULA
  clc
  adc t0
  sta t0
  lda MULB
  adc #0
  sta t1
  lda sh
  sta MULA
  lda #0
  sta m0_
  lda MULB                      ; sh * rh
  tay
  lda MULA
  clc
  adc t1
  sta t1
  tya
  adc #0
  sta m0_
  lda rl
  sta MULB
  lda MULA
  clc
  adc t0
  sta t0
  lda MULB
  adc t1
  sta t1
  bcc :+
  inc m0_
: rts
rowlo:
  .repeat 15, I
  .byte <($e0+I*32)
  .endrepeat
rpb:
  ldx rx
  cpx #32
  bcs rout
  ldx rt
regb:                           ; meio-fio: A = posicao no tile, X = linha, rx = coluna
  cpx #4
  bcc rout
  cpx #15
  bcs rout
  sta ro
  ldy rx
  txa
  cmp coln,y
  bcc rout
  ldy ro
  lda (mp),y
  beq rout
  sta zc
  tya
  ora #$40
  tay
  lda (mp),y
  sta zlo
  tya
  eor #$c0
  tay
  lda (mp),y
  sta zex
  lda rowlo,x
  ora rx
  tay
  bit axs
  bmi rbb_
  cpx #9
  bcs rba3_
  lda c1m,y
  bne :+
  lda zlo
  sta $6200,y
  lda zex
  sta $6600,y
: lda zc
  sta c0m,y
rout:
  rts
rba3_:
  lda c1m+$100,y
  bne :+
  lda zlo
  sta $6300,y
  lda zex
  sta $6700,y
: lda zc
  sta c0m+$100,y
  rts
rbb_:
  cpx #9
  bcs rbb3_
  lda c0m,y
  bne :+
  lda zlo
  sta $6200,y
  lda zex
  sta $6600,y
: lda zc
  sta c1m,y
  rts
rbb3_:
  lda c0m+$100,y
  bne :+
  lda zlo
  sta $6300,y
  lda zex
  sta $6700,y
: lda zc
  sta c1m+$100,y
  rts
rpx:
  ldx rx
  cpx #32
  bcs rout
  ldx rt
regx:                           ; faixa: vai por cima do que o outro eixo tiver posto
  cpx #4
  bcc rout
  cpx #15
  bcs rout
  sta ro
  ldy rx
  txa
  cmp coln,y
  bcc rout
  lda vc,x
  sta mp+1
  lda vd,x
  ora ro
  ora #$40
  tay
  lda (mp),y
  beq rout
  sta zex
  tya
  eor #$40
  tay
  lda (mp),y
  sta zlo
  lda rowlo,x
  ora rx
  tay
  cpx #9
  bcs @p3
  lda zlo
  sta $6200,y
  lda zex
  sta $6600,y
  lda #$80
  bit axs
  bmi :+
  sta c0m,y
  rts
: sta c1m,y
  rts
@p3:
  lda zlo
  sta $6300,y
  lda zex
  sta $6700,y
  lda #$80
  bit axs
  bmi :+
  sta c0m+$100,y
  rts
: sta c1m+$100,y
  rts
; de baixo para cima: rua ou calcada nos tiles vazios, quinas nos cruzamentos
.macro linhac c0, c1, tl, ex
  .local l, cheio, so0, so1, rua, fica, prox
l:
  lda c0,y
  ora c1,y
  bne cheio
  lda fill,x
  sta tl,y
  lda #CHEX
  sta ex,y
prox:
  iny
  cpx right
  inx
  bcc l
  jmp juntan
cheio:
  lda c0,y
  beq so1
  sta v0_
  lda c1,y
  beq so0
  sta v1_
  sty t1
  lda v0_
  and #$7f
  lsr
  lsr
  lsr
  lsr
  lsr
  clc
  adc #B_TQ
  sta $5115
  lda v0_
  and #31
  ora #$a0
  sta mp+1
  lda v1_
  and #$7f
  tay
  lda (mp),y
  sta zlo
  tya
  ora #$80
  tay
  lda (mp),y
  sta zex
  ldy t1
  lda v0_
  and #$80
  sta acode,x
  lda v1_
  and #$80
  sta bcode,x
  lda zex
  beq fica
  sta ex,y
  lda zlo
  sta tl,y
  jmp fica
so0:
  lda v0_
  and #$80
  sta acode,x
  lda bcode,x
  jmp rua
so1:
  lda c1,y
  and #$80
  sta bcode,x
  lda acode,x
rua:
  beq fica
  lda #CHRUA
  sta tl,y
  lda #CHEX
  sta ex,y
fica:
  lda #0
  sta c0,y
  sta c1,y
  lda acode,x
  ora bcode,x
  asl
  lda #CHCAL
  adc #0
  sta fill,x
  jmp prox
.endmacro
junta:
  ldx #31
: lda acode,x
  ora bcode,x
  asl
  lda #CHCAL                    ; rua = calcada + 1
  adc #0
  sta fill,x
  dex
  bpl :-
  lda #0
  sta left
  lda #31
  sta right
  lda #14
  sta row
juntar:                         ; colunas em que a parede nao chega nesta linha
  lda row
  ldx left
: cmp coln,x
  bcs :+
  inx
  cpx #32
  bne :-
  rts
: stx left
  ldx right
: cmp coln,x
  bcs :+
  dex
  bpl :-
: stx right
  tax
  lda rowlo,x
  ora left
  tay
  cpx #9
  ldx left
  bcs :+
  jmp junta2
: linhac c0m+$100, c1m+$100, $6300, $6700
junta2:
  linhac c0m, c1m, $6200, $6600
juntan:
  dec row
  lda row
  cmp #4
  bcc :+
  jmp juntar
: rts

.segment "FIXED"
.include "fixed.inc"
reset:
  sei
  cld
  ldx #$40
  stx $4017
  ldx #$ff
  txs
  inx
  stx $2000
  stx $2001
  stx $4010
  stx $4015
  stx $5204
  stx $5200
  stx $5113
  lda #$44
  sta $5105                     ; $2000 -> CIRAM 0, $2400 -> CIRAM 1
  lda #3
  sta $5100
  lda #2
  sta $5102
  sta $5104                     ; ExRAM como RAM comum ate' a tela ligar
  lda #1
  sta $5103
  bit $2002
: bit $2002
  bpl :-
  txa
: sta $00,x
  sta $0300,x
  sta $0400,x
  sta $0500,x
  sta $0600,x
  sta $0700,x
  inx
  bne :-
: bit $2002
  bpl :-
  lda #3                        ; paginas de 1 KB
  sta $5101
  stx $5130
  lda #B_X
  sta $5116
  jsr hotinit
  jsr init
  lda #0
  sta $2006
  sta $2006
  bit $2002
  lda #$a0
  sta $2000
  cli
mainloop:
  lda vbl                       ; movimento proporcional ao tempo
  tax
  sec
  sbc lastv
  stx lastv
  cmp #8
  bcc :+
  lda #8
: sta tt
  lda #B_X
  sta $5116
  jsr readjoy
.ifdef AUTOTURN
  lda #1
  sta joy
.endif
  jsr update
  jsr traffic
  jsr dosnap
  lda #0
  sta q
  lda #B_Y
  sta $5116
  jsr rays
  jsr project
  jsr edges
  jsr chaol
  jsr floor
  jsr walls
  lda #B_X
  sta $5116
: lda state
  bne :-
  lda #B_X
  sta $5116
  jsr sprites
  jsr under
  jsr cartiles
  lda #0
  sta uppair
  lda rbank
  sta upbank
  eor #1
  sta rbank
  sta wbk
  sta $5113
  inc frames
  inc state
  jmp mainloop

zlog:                           ; distancia zh:zl -> A = log da altura do rodape (usa Y, t1): z = m * 2^k
  lda zl
  sta t1
  ldy #0
  lda zh
  beq :++
: lsr
  ror t1
  iny
  cmp #0
  bne :-
: lda m34,y
  ldy t1
  sta t1
  lda loga,y
  sec
  sbc t1
  bcs :+
  lda #0
: rts
m34: .repeat 9, I
  .byte <(I*OIT)
  .endrepeat

; ---------------------------------------------------------------------- chao ---
; Passo 1, por eixo: coordenada do chao (24 bits, somada tile a tile) -> tipo de celula + classe
; de gradiente = pagina; fracao = indice -> codigo (com bit 7).
.macro hot nl, nh, n0, n1, n2, n3    ; tabelas de salto: 8 entradas por variante
nl: .repeat 8, I
  .byte <(.ident(.concat(n0, .string(I)))-1)
  .endrepeat
  .repeat 8, I
  .byte <(.ident(.concat(n1, .string(I)))-1)
  .endrepeat
  .ifnblank n2
  .repeat 8, I
  .byte <(.ident(.concat(n2, .string(I)))-1)
  .endrepeat
  .repeat 8, I
  .byte <(.ident(.concat(n3, .string(I)))-1)
  .endrepeat
  .endif
nh: .repeat 8, I
  .byte >(.ident(.concat(n0, .string(I)))-1)
  .endrepeat
  .repeat 8, I
  .byte >(.ident(.concat(n1, .string(I)))-1)
  .endrepeat
  .ifnblank n2
  .repeat 8, I
  .byte >(.ident(.concat(n2, .string(I)))-1)
  .endrepeat
  .repeat 8, I
  .byte >(.ident(.concat(n3, .string(I)))-1)
  .endrepeat
  .endif
.endmacro
  hot pal_, pah_, "hxp", "hxn", "hyp", "hyn"
cfl: .repeat 8, I
  .byte <(.ident(.concat("hca", .string(I)))-1)
  .endrepeat
cfh: .repeat 8, I
  .byte >(.ident(.concat("hca", .string(I)))-1)
  .endrepeat
; Um eixo do chao, 32 tiles.  C = 0 (passo positivo) ou 1 (negativo) na entrada de cada tile; typ so' e' relido quando fh muda.
.macro axloop pre, dest, neg, strip
.repeat 32, I
  .if (I .mod 4) = 0
  .if I > 0
  dec cnt
  bpl :+
  rts
:
  .endif
.ident(.concat(pre, .string(I/4))):
  .endif
  lda ty
  adc $8000+I*256,x
  sta p+1
  ldy fm
  lda (p),y
  .if strip
  and #$7f
  .endif
  sta dest+I
  lda fl
  adc dl
  sta fl
  lda fm
  adc dm
  sta fm
  .if neg
  bcs :+
  jsr fixneg
  .else
  bcc :+
  jsr fixpos
  .endif
:
.endrepeat
  rts
.endmacro
; Junta os dois eixos: [codigo x][codigo y] -> tile e ExRAM.  X = (linha & 7) * 32
.macro cbloop pre, h
.repeat 32, I
  .if (I .mod 4) = 0
  .if I > 0
  dec cnt
  bpl :+
  rts
:
  .endif
.ident(.concat(pre, .string(I/4))):
  .endif
  lda acode+I
  sta p+1
  sta q+1
  ldy bcode+I
  lda (p),y
  sta lnt+h*256+I,x
  lda (q),y
  sta exb+15*32+h*256+I,x
.endrepeat
  rts
.endmacro
.segment "HOTA"                 ; banco WHOT da PRG-RAM
  axloop "hxp", acode, 0, 0
  axloop "hxn", acode, 1, 0
  axloop "hyp", bcode, 0, 1
  axloop "hyn", bcode, 1, 1
fixpos:
  inc fh
  ldy fh
  lda typ,y
  sta ty
  clc
  rts
fixneg:
  dec fh
  ldy fh
  lda typ,y
  sec
  sbc #1
  sta ty
  rts
.segment "HOTB"                 ; espaco livre dos bancos 0 e 1 da PRG-RAM
  cbloop "hca", 0
.segment "FIXED"
hotinit:                        ; copia os lacos para a PRG-RAM
  lda #WHOT
  sta $5113
  lda #B_H
  sta $5114
  lda #>__HOTA_LOAD__
  sta p+1
  lda #>__HOTA_RUN__
  sta q+1
  ldx #>(__HOTA_SIZE__+255)
  jsr hotcopy
  lda #126 | $80
  sta $5114
  lda #0
  jsr @b
  lda #1
@b:
  sta $5113
  lda #>__HOTB_LOAD__
  sta p+1
  lda #>__HOTB_RUN__
  sta q+1
  ldx #>(__HOTB_SIZE__+255)
hotcopy:
  ldy #0
  sty p
  sty q
: lda (p),y
  sta (q),y
  iny
  bne :-
  inc p+1
  inc q+1
  dex
  bne :-
  rts
.import __HOTA_LOAD__, __HOTA_RUN__, __HOTA_SIZE__, __HOTB_LOAD__, __HOTB_RUN__, __HOTB_SIZE__
axisrun:                        ; X = 0: x/angle, 3: y/angv.  Prepara P e DP e corre os tiles
  ldy row
  lda #B_P
  sta $5114
  lda ppg,y
  sta p+1
  ldy angle
  cpx #0
  beq :+
  ldy angv
: sty ai
  lda posx+2,x                  ; camera << 7
  lsr
  sta t1
  lda posx+1,x
  ror
  sta t0
  lda #0
  ror
  clc
  adc (p),y
  sta fl
  inc p+1
  lda t0
  adc (p),y
  sta fm
  inc p+1
  lda t1
  adc (p),y
  sta fh
  inc p+1
  lda (p),y
  sta dl
  inc p+1
  lda (p),y
  sta dm
  ldx #0
  asl
  bcc :+
  dex
: stx dh
  lda grp                       ; + 4*grp*DP
  beq @go
  asl
  asl
  sta MULA
  lda dl
  sta MULB
  lda MULA
  clc
  adc fl
  sta fl
  lda MULB
  adc fm
  sta fm
  bcc :+
  inc fh
: lda dm
  sta MULB                      ; MULA continua = 4*grp
  lda MULA
  clc
  adc fm
  sta fm
  lda MULB
  adc fh
  sta fh
  lda dh
  beq @go
  lda grp
  asl
  asl
  eor #$ff
  sec
  adc fh
  sta fh
@go:
  lsr ai                        ; classes: 2 linhas por banco, angulo / 2
  lda row
  lsr
  bcc :+
  tay
  lda ai
  ora #$80
  sta ai
  tya
  clc
: adc #B_CLS
  sta $5114
  ldy row
  lda fgrp,y
  ldx axs
  beq :+
  adc #2                        ; C = 0
: sta $5115
  clc
  adc #1
  sta $5116
  lda grpn
  sta cnt
  ldy fh
  lda typ,y
  sta ty
  lda grp
  ora axs
  ldy dh
  beq :+
  dec ty
  ora #8
: tay
  ldx ai
  lda pah_,y
  pha
  lda pal_,y
  pha
  lda dh
  lsr                           ; C = passo negativo
  rts

floor:
  lda #0
  sta p
  sta q                         ; q = $80 so' no passo 2
  sta left
  lda #31
  sta right
  lda angle                     ; setor da camera: qual eixo usa a lista 0 de codigos
  clc
  adc #32
  and #64
  sta fsw
  lda #3                        ; so' as 4 linhas junto do horizonte: as outras sao retas (chaol)
  sta row
floorrow:                       ; colunas em que a parede nao chega nesta linha
  lda row
  ldx left
: cmp coln,x
  bcs :+
  inx
  cpx #32
  bne :-
  lda #0
  sta q
  rts
: stx left
  ldx right
: cmp coln,x
  bcs :+
  dex
  bpl :-
: stx right
  txa
  lsr
  lsr
  sta grpn
  lda left
  lsr
  lsr
  sta grp
  eor #$ff
  sec
  adc grpn
  sta grpn
  lda #WHOT
  sta wbk                       ; antes do registrador: uma interrupcao no meio repoe o banco certo
  sta $5113
  lda #16                       ; lista 1 -> bcode
  sta axs
  ldx #3
  lda fsw
  beq :+
  ldx #0
: jsr axisrun
  lda #0                        ; lista 0 -> acode
  sta axs
  ldx #0
  lda fsw
  beq :+
  ldx #3
: jsr axisrun
  lda rbank
  sta wbk
  sta $5113
  ldy row
  ldx fpbk,y
  stx $5114
  inx
  stx $5115
  inx
  stx $5116
  lda #$80
  sta q
  lda grpn
  sta cnt
  jsr combine
floornext:
  dec row
  bmi :+
  jmp floorrow
: lda #0
  sta q
  rts
combine:
  tya
  and #7
  lsr
  ror
  ror
  ror
  tax
  ldy grp
  lda cfh,y
  pha
  lda cfl,y
  pha
  rts
.macro jtab nl, nh, pre, n
nl: .repeat n, I
  .byte <(.ident(.concat(pre, .string(I)))-1)
  .endrepeat
nh: .repeat n, I
  .byte >(.ident(.concat(pre, .string(I)))-1)
  .endrepeat
.endmacro

; ------------------------------------------------------------------- paredes ---
; indice das tabelas de salto = n. de linhas (0-15)
walls:
  ldx #0
walltile:
  lda colw,x
  bne :+
  jmp skycol
: lda colvb,x
  sta $5114
  lda colvt,x
  sta $5115
  lda colvl,x
  sta pl
  lda colvp,x
  sta pl+1
  lda colul,x
  sta ph
  lda colup,x
  sta ph+1
  ldy coln,x
  lda ajh,y
  pha
  lda ajl,y
  pha
  rts
.repeat 15, I
.ident(.concat("va", .string(15-I))):
  ldy #14-I
  lda (pl),y
  sta vc+14-I
.endrepeat
va0:
  ldy colm,x
  lda bjh,y
  pha
  lda bjl,y
  pha
  rts
.repeat 15, I
.ident(.concat("vb", .string(15-I))):
  ldy #14-I
  lda (ph),y
  sta vd+14-I
.endrepeat
vb0:
  lda #0
  sta p
  lda #$80
  sta q
  lda colpal,x
  sta axis
  lda colpb,x
  sta $5114
  clc
  adc #1
  sta $5115
  ldy coln,x
  lda cjh,y
  pha
  lda cjl,y
  pha
  ldy colu,x
  rts
.repeat 15, I
.ident(.concat("wa", .string(15-I))):
  lda vc+14-I
  sta p+1
  sta q+1
  lda (p),y
  sta lnt+(14-I)*32,x
  lda (q),y
  ora axis
  sta exb+(29-I)*32,x
.endrepeat
wa0:
  lda colpt,x
  sta $5114
  clc
  adc #1
  sta $5115
  adc #1
  sta $5116
  ldy colm,x
  lda djh,y
  pha
  lda djl,y
  pha
  ldy coluu,x
  rts
.repeat 15, I
.ident(.concat("wb", .string(15-I))):
  lda vd+14-I
  sta p+1
  sta q+1
  lda (p),y
  sta unt+I*32,x
  lda (q),y
  ora axis
  sta exb+I*32,x
.endrepeat
wb0:
skycol:                         ; ceu acima do telhado
  ldy colm,x
  lda ejh,y
  pha
  lda ejl,y
  pha
  lda #$ff                      ; tile $3fff na paleta 3
  rts
.repeat 15, I
.ident(.concat("sk", .string(I))):
  sta unt+(14-I)*32,x
  sta exb+(14-I)*32,x
.endrepeat
sk15:
  inx
  cpx #32
  beq :+
  jmp walltile
: lda #0
  sta pl
  sta ph
  sta q
  rts
  jtab ajl, ajh, "va", 16
  jtab bjl, bjh, "vb", 16
  jtab cjl, cjh, "wa", 16
  jtab djl, djh, "wb", 16
  jtab ejl, ejh, "sk", 16

; --------------------------------------------------------------- interrupcoes ---
nmi:
  pha
  txa
  pha
  bit $2002
  lda #4                        ; 4 pares de linhas por vblank; 3 se houver sprites alternando
  sta upn
  ldx liveflk
  beq @noflk
  ldx state
  cpx #6
  beq @noflk
  dec upn
  lda live
  sta $5113
  lda #0
  sta $2003
  lda vbl
  and #1
  ora #>oama
  sta $4014
@noflk:
  lda upbank
  sta $5113
  ldx state
  beq :+
  cpx #1
  beq uploads
  jmp swap
: jmp nmidone
uploads:                        ; envia para a nametable escondida
  ldx uppair
  lda front
  eor #1
  asl
  asl
  ora uph,x
  sta $2006
  lda upl,x
  sta $2006
  txa
  clc
  adc upn
  sta uppair
  lda upx,x
  pha
  lda upg,x
  tax
  lda upjh,x
  sta upvec+1
  lda upjl,x
  sta upvec
  pla
  tax
  jmp (upvec)
.repeat 4, P
.ident(.concat("up", .string(P))):
  .repeat 64, I                 ; nunca cruza pagina: 8 ciclos por byte
  lda unt+P*256+I,x
  sta $2007
  .endrepeat
  dec upn
  bne :+
  jmp updone
: txa
  clc
  adc #64
  tax
  beq :+
  jmp .ident(.concat("up", .string(P)))
:
.endrepeat
updone:
  lda uppair
  cmp #15
  bcc :+
  lda #5
  sta state
: jmp nmidone
swap:
  lda #2
  sta $5104
  lda mask
  bne :+
  jsr excopy                    ; 1o quadro, tela apagada: copia tudo aqui
  jmp @last
: cpx #6
  beq @last
  jmp nmidone                   ; a IRQ nao copiou (nao deveria acontecer)
@last:                         ; linha 29
  ldx #$a0
  lda #$c0
  sta exlim
  jsr ex3
  lda #0
  sta $2003
  ldx upbank
  stx live
  lda bfk,x
  sta liveflk
  txa                           ; 8 paginas de sprites
  asl
  asl
  asl
  tax
  lda #2
  sta $5130
  lda slotb,x
  sta $5120
  lda slotb+1,x
  sta $5121
  lda #3
  sta $5130
  .repeat 6, I
  lda slotb+2+I,x
  sta $5122+I
  .endrepeat
  lda #2
  sta $5130
  lda #0
  sta $5128
  sta $5129
  sta $512a
  sta $512b                     ; o do fundo por ultimo
  ldx upbank
  lda #>oama
  sta $4014
  lda #$3f                      ; paleta 2 dos sprites: lanterna ou roupa
  sta $2006
  lda #$19
  sta $2006
  lda bp1,x
  sta $2007
  lda bp2,x
  sta $2007
  lda bp3,x
  sta $2007
  lda front
  eor #1
  sta front
  lda #0
  sta state
  lda #$1e
  sta mask
nmidone:
  lda #1
  sta $5104                     ; ExRAM = atributos estendidos
  lda wbk
  sta $5113
  lda #0
  sta $2006
  sta $2006
  sta irqn
  lda #$a0
  ora front
  sta $2000
  lda #0
  sta $2005
  sta $2005
  lda #119
  sta $5203
  lda #$80
  sta $5204
  lda #1
  sta $5130                     ; livro de cima
  lda mask
  sta $2001
  inc vbl
  pla
  tax
  pla
  rti
uph: .repeat 15, I
  .byte $20+(I*64)/256
  .endrepeat
upl: .repeat 15, I
  .byte (I*64) .mod 256
  .endrepeat
upx = upl
upg: .repeat 15, I
  .byte I/4
  .endrepeat
upjl: .byte <up0,<up1,<up2,<up3
upjh: .byte >up0,>up1,>up2,>up3

.macro delay k                  ; 7k+1 ciclos
  lda #k
: sec
  sbc #1
  bne :-
.endmacro
irq:                            ; linha 119: livro de baixo; linha 159: copia da ExRAM
  pha
  txa
  pha
  bit $5204
  lda irqn
  bne irqcopy
  delay 8
  ldx #0
  stx $5130                     ; cai no hblank
  lda state
  cmp #5
  bne :+
  lda #159
  sta $5203
  inc irqn
  bne :++
: lda #0
  sta $5203
: pla
  tax
  pla
  rti
irqcopy:
  lda #0
  sta $5203
  lda upbank
  sta $5113
  jsr excopy
  inc state
  lda wbk
  sta $5113
  pla
  tax
  pla
  rti

.macro expage n, lim            ; ~300 ciclos por linha de tiles = 2.65 scanlines
  .local loop
loop:
  .repeat 32, I
  lda exb+n*256+I,x
  sta EXRAM+n*256+I,x
  .endrepeat
  txa
  clc
  adc #32
  tax
  .ifnblank lim
  cpx lim
  .endif
  beq :+
  jmp loop
:
.endmacro
excopy:                         ; linhas 0-28
  ldx #0
  expage 0
  expage 1
  expage 2
  lda #$a0
  sta exlim
ex3:
  expage 3, exlim
  rts

cover:                          ; carro X, mais perto que o jogador: C = 1 se o cobre na tela (largura real da vista)
  jsr heading
  jsr setview
  ldy ovw,x
  lda $8600,y
  asl
  asl
  asl
  sta t0                        ; largura
  lda $8700,y
  ldy omir,x
  beq :+
  clc
  adc t0
  eor #$ff
  clc
  adc #1
: ldy #0                        ; borda esquerda = osl + deslocamento
  cmp #0
  bpl :+
  dey
: clc
  adc osl,x
  sta m0
  tya
  adc osh,x
  sta m1
  ldy #0
  lda mode
  beq :+
  iny
: lda m0                        ; esquerda >= limite direito do jogador: nao cobre
  cmp phi,y
  lda m1
  sbc #0
  bvc :+
  eor #$80
: bpl @no
  lda m0
  clc
  adc t0
  sta m0
  lda m1
  adc #0
  sta m1
  lda plo,y                     ; direita <= limite esquerdo: nao cobre
  cmp m0
  lda #0
  sbc m1
  bvc :+
  eor #$80
: bpl @no
  sec
  rts
@no:
  clc
  rts
; Copia dos carros no fundo quando ha' sprites demais: do mais longe para o mais perto, so' carros em linhas com mais de 8 sprites.
under:
  ldx rbank
  lda bfk,x
  bne :+
  rts
: lda #B_CAR
  sta $5114
  ldy nord
@o:
  dey
  bpl :+
  lda #0
  sta pl
  sta ph
  sta q
  rts
: sty row
  ldx ord,y
  cpx #1
  beq @o
  cpx #0
  bne :+
  lda mode                      ; o carro dirigido ja' tem os seus tiles
  beq @o
: ldy ovw,x
  cpy #NUV
  bcc *+5
  jmp @on
  lda ody,x                     ; y arredondado para 4: fase 0/4 e linha
  clc
  adc #2
  and #$fc
  sta t1
  lda osl,x                     ; x arredondado para 2
  clc
  adc #1
  and #$fe
  sta t0
  lda osh,x
  adc #0
  sta m1
  lda t0
  ldy omir,x
  bne :+
  eor #$ff
  clc
  adc #1
: and #6                        ; fase x: (-x) & 7, ou x & 7 se espelhado
  sta cnt
  lsr
  clc
  adc #B_UN
  sta $5115
  lda t1                        ; ponteiro do registro
  and #4
  beq :+
  lda #64
: clc
  adc ovw,x
  tay
  lda $a000,y
  sta pl
  lda $a100,y
  sta pl+1
  lda t1                        ; 1a linha = (dy + fase) / 8 + r0
  clc
  adc #4
  lsr
  lsr
  lsr
  cmp #16
  bcc :+
  ora #$e0
: ldy #0
  clc
  adc (pl),y
  sta uy
  lda omir,x                    ; coluna da origem = (x +- fase) / 8
  bne @mx
  lda t0
  clc
  adc cnt
  sta t0
  bcc @cx
  inc m1
  bcs @cx
@mx:
  lda t0
  and #$f8
  sta t0
@cx:
  lda m1
  lsr
  ror t0
  lsr
  ror t0
  lsr
  ror t0
  iny
  lda omir,x
  bne :+
  lda t0
  clc
  adc (pl),y
  jmp @c0
: lda t0                        ; espelhado: origem - 1 - c, para a esquerda
  clc
  sbc (pl),y
@c0:
  sta uc
  iny
  lda (pl),y
  sta uh
  iny
  lda (pl),y
  sta uw
  lda pl
  clc
  adc #4
  sta pl
  bcc :+
  inc pl+1
:
  ldy uy                        ; alguma linha do carro com mais de 8?
  lda uh
  sta cnt
@chk:
  cpy #30
  bcs @cn
  tya
  asl
  asl
  asl
  sty t1
  tay
  lda #8
  cmp lcnt+2,y
  bcc @go
  cmp lcnt+6,y
  bcc @go
  ldy t1
@cn:
  iny
  dec cnt
  bne @chk
@on:
  ldy row
  jmp @o
@go:
  lda ozl,x
  sta zl
  lda ozh,x
  sta zh
  lda omir,x
  asl
  sta t1                        ; $80 se espelhado: tile ^ 128
  ldy ovw,x
  lda uzg,y
  cpx #2                        ; vermelho: paleta 0; taxi: 1; prata: 3 e outro jogo de paginas
  bcc :+
  ora #$40
  pha
  txa
  lsr
  pla
  bcc :+
  adc #$80+UNG-1                ; C = 1
: sta m1
@row:
  lda uy
  sec
  sbc #15
  cmp #15
  bcs @rn
  sta t0                        ; q -> lnt, ph -> exb (linha): exb+15*32 = lnt+$400
  .assert exb+15*32 = lnt+$400, error
  lsr
  lsr
  lsr
  sta q+1
  lda t0
  asl
  asl
  asl
  asl
  asl
  clc
  adc #<lnt
  sta q
  sta ph
  lda q+1
  adc #>lnt
  sta q+1
  adc #4                        ; C = 0
  sta ph+1
  ldy #0
  ldx uc
@cell:
  lda (pl),y
  cmp #127
  beq @cs
  cpx #32
  bcs @cs
  eor t1
  sta m0
  lda czl,x                     ; parede na frente
  cmp zl
  lda czh,x
  sbc zh
  bcc @cs
  sty t0
  txa
  tay
  lda m0
  sta (q),y
  asl                           ; tiles de cromado: paleta da rua
  cmp #UNF*2
  lda m1
  bcc :+
  ora #$c0
: sta (ph),y
  ldy t0
@cs:
  bit t1
  bmi :+
  inx
  inx
: dex
  iny
  cpy uw
  bne @cell
@rn:
  inc uy
  lda pl
  clc
  adc uw
  sta pl
  bcc :+
  inc pl+1
: dec uh
  bne @row
  ldy row
  jmp @o
plo: .byte 105, 121
phi: .byte 151, 135

.segment "VECTORS"
  .word nmi, reset, irq
