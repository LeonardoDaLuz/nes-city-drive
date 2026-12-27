#!/usr/bin/env python3
"""Cidade do NES City Drive (MMC5).  1 celula = 3.5 m = 1 faixa; posicoes em 8.8.
Sem espelho: 30 linhas de tiles.  Metade de cima e de baixo usam livros de 16384 tiles separados.
Parede: tile = par (codigo V: linhas horizontais, codigo U: linhas verticais).
Chao: linhas de tiles 4 a 14 por retas exatas (linhas.py); 0 a 3, perto do horizonte, por par de codigos (x, y).
Os codigos e os tiles sao treinados contra o render exato do PC (exato.py)."""
import math, multiprocessing, os, sys, time
import numpy as np
from vqlib import nearest, vq
import carro, fundo, objetos
F = 176.0; EYE = carro.EYE/3.5; HZ = F*EYE                   # altura do olho em celulas; altura (px) do rodape = HZ/z
# ------------------------------------------------------------------ cenario -------
# mapa 32x32: 0 vazio, $ff borda (raio perdido: ceu), predio = $80 | variante (altura) << 2 | paleta
MISS = 0xff
SPANS = [(1, 3), (8, 9), (10, 13), (18, 21), (22, 23), (28, 30)]      # terrenos em cada eixo; ruas em 5-6, 15-16 e 25-26
def make_map():
    """predio = $80 | paleta das faces leste/oeste << 3 | variante << 2 | paleta das faces norte/sul"""
    m = np.zeros((32, 32), int); m[[0, 31]] = MISS; m[:, [0, 31]] = MISS
    for j, (y0, y1) in enumerate(SPANS):
        for i, (x0, x1) in enumerate(SPANS):
            p = (i+j+j//2) % 3; m[y0:y1+1, x0:x1+1] = 0x80 | (p+1) % 3 << 3 | ((3*i+5*j+i*j) % 3 != 0) << 2 | p
    for k, r in enumerate((slice(4, 8), slice(24, 28))):                 # predios fecham as pontas das ruas de fora
        m[0, r], m[31, r], m[r, 0], m[r, 31] = 0x8c+k, 0x91-k, 0x85+8*k+8, 0x82+8*k
    return m
GRID = make_map(); SOLID = GRID >= 128
# tons dos desenhos: 0 ceu, 1 preto, 2 cor da paleta (predio; faixa amarela no chao), 3 escuro (asfalto, vidro), 4 claro (calcada, moldura).
# A cor comum e' o preto.  Tile com ceu, e chao sem amarelo, usa a paleta 3 (claro, escuro, ceu): na borda contra o ceu o predio sai em cinza
PAL = carro.BGPALS; YEL = 1                             # paleta dos tiles de chao com a faixa do meio
def encode(P, sp): return np.where(sp[:, None, None], np.array([3, 0, 2, 2, 1])[P], np.array([0, 0, 1, 2, 3])[P]).astype(np.uint8)
def comceu(P): return (P == 0).any((1, 2))
def semfaixa(P): return ~(P == 2).any((1, 2))
START, CAR = (16.0, 22.4, 192), (17.02, 20.6, 192)         # personagem (camera DIST celulas atras) e carro estacionado
OFF = np.round(np.cos(np.arange(256)*math.pi/128)*carro.DIST*256).astype(int)
A256 = np.arange(256); XC = np.arange(8)-3.5
HMN = 3.0; OIT = 34; LSTEP = math.log(2)/OIT; hL = lambda L: HMN*np.exp(np.asarray(L, float)*LSTEP)          # uma oitava = 34 passos inteiros
# altura da base dos predios (metade de baixo): passo quase constante em pixels, onde a base aparece na tela
HB = np.concatenate([2+np.arange(200)*.6, 122+np.arange(38)*.8, 152.4*np.exp(np.arange(1, 19)*math.log(500/152.4)/18)])
SMAG = [0, .12, .3, .5, .75, 1.05, 1.42, 1.9, 2.55, 3.5, 4.9, 7.]      # inclinacao das linhas a 120 px do horizonte
SV = np.array(SMAG+[-v for v in SMAG]); SETS = np.array([k//3 for k in range(24)]); NSET = 8
NVL, NVU, NU, NCUT, ND, NUU = 64, 96, 128, 14, 32, 2; ULIST = np.array([k//6 for k in range(12)]*2)
GROUPS = [0, 0, 1, 1]; NG = 2; NCLASS, NCODE = 21, [96, 128]
# setor da camera: o eixo mais alinhado com ela usa a lista 0 de codigos (pagina da tabela de pares), o outro a lista 1 (indice na pagina)
def sector(a): return (np.asarray(a)+32 >> 6) & 1
NTFLOOR = 4500; NTLOW, NTUP = 14080-NTFLOOR, 16100   # baixo: paredes + chao <= 14080 (sobram 9 paginas: carro dirigido e copias dos outros)
DMIN, DMAX = .0012, .3
_t, _a = np.meshgrid(np.arange(32), A256, indexing='ij'); _sc = (8*_t-124)/F
RX = np.cos(_a*math.pi/128)-_sc*np.sin(_a*math.pi/128); _ar = np.maximum(abs(RX), 1e-6)
WW = np.minimum(0x7fffff, np.round(65536/_ar)).astype(int); DD, DF = WW >> 8, WW & 255; NEG = RX < 0      # distancia por celula, 7.16
RR = np.round(_ar*32768).astype(int)
SL = abs(120*abs(np.sin(_a*math.pi/128))[..., None]/F/_ar[..., None]-np.array(SMAG)).argmin(2)
LR = np.clip(np.round(-np.log(_ar)/LSTEP)+13, 0, 255).astype(int)
for _q in (WW, DD, DF, RR, SL, LR): _q[:, 128:] = _q[:, :128]                       # |r| se repete a cada meia volta: meia tabela basta
DVAL = DMIN*(DMAX/DMIN)**(np.arange(ND)/(ND-1))
DTAB = np.clip(np.round(np.log(np.exp((np.arange(512)-13)*LSTEP)*HZ/hL(255)/F/DMIN)/math.log(DMAX/DMIN)*(ND-1)), 0, ND-1).astype(int)
# distancia z (8.8) = m * 2^k, m de 8 bits: altura = LOGZ[m] - 34k; altura da base = LOWH[k][m]
_m = np.arange(256)+.35; LOGZ = np.clip(np.round(np.log(HZ/(_m/256)/HMN)/LSTEP), 0, 255).astype(int)
LOWH = np.array([abs(np.log(HB)[None]-np.log(HZ/((np.arange(256)+(.35 if k == 0 else .5))*2**k/256))[:, None]).argmin(1) for k in range(6)])
def norm(z): return next((int(z) >> k, k) for k in range(9) if int(z) >> k < 256)
def zlog(z): m, k = norm(z); return max(0, int(LOGZ[m])-OIT*k)
INVD = np.minimum(255, np.round(16/DVAL/256)).astype(int)                 # px*16 por 1/256 de celula
CELLS = GRID.ravel()
def colunas(P):
    """as 32 colunas de cada camera (px, py, a), com as contas inteiras do 6502 -> dict de arrays [n, 32].  cut: 0 = inteira; 1-7 borda direita, 8-14 esquerda"""
    P = np.asarray(P).reshape(-1, 3); px, py, a = (P[:, k:k+1] for k in range(3)); av = (a-64) & 255; tx = np.arange(32)[None]; dx, dy, nx, ny = DD[tx, a], DD[tx, av], NEG[tx, a], NEG[tx, av]
    xl, yl = px & 255, py & 255; fx, fy = np.where(nx, xl, 255-xl), np.where(ny, yl, 255-yl); X, Y = (fx*(dx & 255) >> 8)+fx*(dx >> 8), (fy*(dy & 255) >> 8)+fy*(dy >> 8)
    m = np.broadcast_to((py >> 8)*32+(px >> 8), X.shape).copy(); ax = np.zeros(X.shape, int); v = np.zeros(X.shape, int); on = np.ones(X.shape, bool)
    while on.any():
        h = on & (X < Y); g = on & ~h; m += np.where(h, np.where(nx, -1, 1), 0)+np.where(g, np.where(ny, -32, 32), 0); ax = np.where(on, np.where(h, 0, 1), ax); X = X+np.where(h, dx, 0); Y = Y+np.where(g, dy, 0); v = np.where(on, CELLS[m], v); on = v < 128
    y = ax == 1; neg = np.where(y, ny, nx); cel = np.where(y, m >> 5, m & 31); cam = np.where(y, py, px); D = np.where(neg, cam-(cel+1)*256, cel*256-cam) & 0xffff; W = np.where(y, WW[tx, av], WW[tx, a]); H, M, K = W >> 16, W >> 8 & 255, W & 255; Dh, Dl = D >> 8, D & 255
    z = ((Dh*H & 255) << 8)+Dh*M+(Dh*K >> 8)+Dl*H+(Dl*M >> 8)+1 & 0xffff; zh, zl = z >> 8, z & 255; R = np.where(y, RR[tx, a], RR[tx, av]); rn = np.where(y, nx, ny); Rl, Rh = R & 255, R >> 8
    uf = ((zh*Rl)+(zl*Rh)+((zh*Rh & 255) << 8)+(zl*Rl >> 8) & 0xffff) >> 7 & 255; base = np.where(y, xl, yl); u = np.where(rn, base-uf, base+uf) & 255; u = np.where(np.where(y, ~ny, nx), u ^ 255, u)
    k = np.zeros(z.shape, int); q = z.copy()
    for _ in range(8): g = q > 255; q = np.where(g, q >> 1, q); k += g
    q = np.where(k > 5, 255, q); k = np.minimum(k, 5); L = np.maximum(0, LOGZ[q]-OIT*k); i = np.where(y, av, a); sg = ~((i >= 128) ^ neg); s = SL[tx, i]+12*sg
    c = dict(L=L, hl=LOWH[k, q], s=s, d=DTAB[255-L+LR[tx, i]], u=u, pal=np.where(y, v & 3, v >> 3 & 3), var=v >> 2 & 1, cut=np.zeros(z.shape, int), ceu=v == MISS, z=z)
    o = {n: w.copy() for n, w in c.items()}                                 # borda do predio contra o ceu, com precisao de pixel
    for side, dn in ((1, 1), (0, -1)):
        for r, x in zip(*np.nonzero(~c['ceu'])):
            n = x+dn
            if not 0 <= n < 32 or not c['ceu'][r, n]: continue
            k = (255-c['u'][r, x] if side else c['u'][r, x])*int(INVD[c['d'][r, x]]) >> 4      # px do centro da coluna ate' a borda
            if k < 4: o['cut'][r, x] = k+4 if side else 7+4-k
            elif k > 4:
                for w in ('L', 'hl', 's', 'd', 'u', 'pal', 'var', 'z'): o[w][r, n] = c[w][r, x]
                o['cut'][r, n] = min(k-4, 7) if side else 7+8-min(k-4, 7); o['ceu'][r, n] = False
    return o
def columns(px, py, a):
    """por coluna: None (ceu) ou dict"""
    c = colunas([(px, py, a)]); return [None if c['ceu'][0, x] else {k: int(v[0, x]) for k, v in c.items()} for x in range(32)]
# ------------------------------------------------------------------- texturas ------
# alturas em metros a partir do olho (1.65 m), em unidades do olho
E = carro.EYE; VIT0, VIT1, SIGN1 = (E-.5)/E, (2.7-E)/E, (3.35-E)/E; W0, PITCH, WA, WB = (3.9-E)/E, 3.0/E, .75/E, 2.25/E
FLOORS = [4, 6]; TOP = [W0+PITCH*n+.75/E for n in FLOORS]
CRS, CRSMIN = .42/E, 15.0                               # fiada de tijolo; altura (px) do olho a partir da qual aparece
def courses(w, h, e, var, k):
    """parede lisa (0) -> 10/11 fiadas alternadas (tracos), 12 friso.  var 0 tijolo, 1 placas com frisos"""
    per = np.where(var == 0, CRS, 2.4*CRS); q = w/per; f = q-np.floor(q); line = (f < np.maximum(.03/per, 1.05*e/per)) & (h > np.where(var == 0, CRSMIN, 11)); 
    return np.where((k == 0) & line, np.where(var == 0, 10+(np.floor(q) % 2).astype(int), 12), k)
def vlow(L, s, t, cont=False):
    """0 parede, 1 janela, 2 janela parte de cima, 3 peitoril, 4 linha escura, 5 faixa clara, 6 vitrine, 7 chao, 8 ceu, 9 moldura da vitrine, 10-12 tijolo, 13 mercadoria, 14 toldo, 15 cornija"""
    L, s, t = (np.asarray(v).reshape(-1, 1, 1) for v in (L, s, t)); h = hL(L); T = s/120 if cont else np.array(SMAG)[s % 12]*np.where(s >= 12, -1, 1)/120
    r = 8*t+np.arange(8)[None, :, None]+.5; w = r/np.maximum(h*(1+T*XC[None, None, :]), .5); e = .5/h
    k = np.where(w < VIT0, 6, 0); k = np.where((w > .36) & (w < VIT0), 13, k); k = np.where(abs(w-VIT0) < np.maximum(.045, e), 9, k); k = courses(w, h, e, 0*s, k); k = np.where((w > 1-np.maximum(.05, 1.2*e)), 4, k); return np.where(w >= 1, 7, k).astype(np.uint8)
def vup(L, s, t, var, cont=False):
    L, s, t, var = (np.asarray(v).reshape(-1, 1, 1) for v in (L, s, t, var)); h = hL(L); T = s/120 if cont else np.array(SMAG)[s % 12]*np.where(s >= 12, -1, 1)/120
    r = 8*t+7-np.arange(8)[None, :, None]+.5; w = r/np.maximum(h*(1+T*XC[None, None, :]), .5); e = .5/h; top = np.array(TOP)[var]
    f = (w-W0) % PITCH; k = np.where((f > WA) & (f < WB), np.where(f > WA+.55*(WB-WA), 2, 1), 0); k = np.where((f <= WA) & (f > WA-np.maximum(.09, 1.1*e)), 3, k)
    k = np.where((w < W0) | (w > top-.75/E), 0, k); k = courses(w, h, e, var, k)
    k = np.where(w < SIGN1, 14, k); k = np.where(abs(w-SIGN1) < np.maximum(.03, e), 4, k); k = np.where(w < VIT1, 6, k); k = np.where(abs(w-VIT1) < np.maximum(.03, e), 4, k)
    c = np.maximum(.22, 1.5*e); k = np.where(w > top-2*c, 15, k); k = np.where(w > top-c, 5, k); return np.where(w > top, 8, k).astype(np.uint8)
def umaskp(dd, u):
    """uma coluna de pixels por entrada: compressao dd e posicao u (0-1) exatas"""
    return umask(None, None, np.asarray(dd, float).reshape(-1, 1), np.asarray(u, float).reshape(-1, 1))
def umask(d, u, dd=None, q=None):
    """[n][3][x]: linha das janelas / da vitrine / bits (1 junta A, 2 junta B, 4 listra).  0 parede, 1 moldura, 2 vidro, 3 vidro com persiana, 4 quina"""
    if dd is None: dd = DVAL[np.asarray(d)].reshape(-1, 1); q = (np.asarray(u).reshape(-1, 1)+.5)/256+XC[None, :]*dd
    q = q-np.floor(q); hw = np.maximum(.012, .5*dd)
    p = q*2 % 1; n = q >= .5; k = np.where((p > .22) & (p < .78), np.where(n, 3, 2), 0); k = np.where((abs(p-.5) < 2*np.maximum(.012, .45*dd)) & (dd < .06), 1, k)
    edge = (q < hw) | (q > 1-hw); k = np.where(edge, 4, k)
    v = np.where((q > .08) & (q < .92), 2, 0); v = np.where((abs(q-.36) < hw) | (abs(q-.64) < hw) | (abs(q-.08) < hw) | (abs(q-.92) < hw), 1, v); v = np.where(edge, 4, v)
    j = lambda o: (((q*4+o) % 1 < .5) & (dd < .03)).astype(int); b = j(0)+2*j(.5)+4*((q*8 % 1 < .5) & (dd < .07))
    return np.stack([k, v, b], 1).astype(np.uint8)
CUTS = np.array([[[9 if (x >= c if c < 8 else x < c-7) else 0 for x in range(8)]]*2+[[0]*8] for c in range(1, 15)], np.uint8)   # borda: 9 = fora
def wcompose(v, u, up):
    uw, uf, ub = u[:, 0:1, :], u[:, 1:2, :], u[:, 2:3, :]; k = np.full(v.shape, 2, np.uint8)
    win = (v == 1) | (v == 2); k = np.where(win, np.choose(np.minimum(uw, 5), [2, 3, 1, 1, 1, 2]), k); k = np.where((v == 2) & (uw == 3), 3, k); k = np.where((v == 2) & (uw == 2), 0, k); k = np.where((v == 3) & (uw >= 1) & (uw <= 3), 3, k)
    shop = (v == 6) | (v == 13); k = np.where(shop, np.choose(np.minimum(uf, 5), [2, 3, 1, 1, 1, 2]), k); k = np.where((v == 13) & (uf == 2) & (ub & 4 > 0), 4, k); k = np.where((v == 9) & (uf >= 1) & (uf <= 3), 3, k)
    brick = (v >= 10) & (v <= 12); k = np.where(((v == 10) & (ub & 1 > 0)) | ((v == 11) & (ub & 2 > 0)) | (v == 12), 1, k); k = np.where(((v == 0) | brick) & (uw == 4), 1, k)
    k = np.where((v == 14) | (v == 15), np.where(ub & 4 > 0, 2, 3), k)
    k = np.where(v == 4, 1, k); k = np.where(v == 5, 3, k); k = np.where(v == 7, 3, k); k = np.array([4, 3, 2, 4, 3], np.uint8)[k]      # tons; o reflexo do ceu na janela vira claro
    return np.where((v == 8) | (uw == 9), np.where(up | (v == 8), 0, 4), k).astype(np.uint8)
# zonas do chao, por coordenada: classe (0 calcada, 3 asfalto, 4 eixo) + bit 8: tracejado (SOLIDA=0).  So' linhas retas: a zebra gastava quase todos os
# 96-128 codigos por grupo, e o meio-fio e a faixa do meio saiam com a inclinacao errada
SOLIDA = bool(int(os.environ.get('SOLIDA', 1)))
def zones(q, px):
    road = np.maximum(15-q, q-17) < 0; z = np.where(road, np.where(abs(q-16) < np.maximum(.045, .55*px), 4, 3), 0)
    return (z+8*(SOLIDA | (q % 2 > .3) & (q % 2 < 1.3))).astype(np.uint8)
def fmask(p, gx, gy):
    p, gx, gy = (np.asarray(v, float).reshape(-1, 1, 1) for v in (p, gx, gy)); return zones(p+gx*XC[None, None, :]+gy*XC[None, :, None], np.maximum(np.hypot(gx, gy), 1e-6)*np.ones((1, 8, 8)))
def fcompose(a, b):
    ca, cb = a & 7, b & 7; ra, rb = ca >= 3, cb >= 3; k = np.where(ra | rb, 3, 4).astype(np.uint8)
    for r, o, s, w in ((ra & ~rb, a, b, ca), (rb & ~ra, b, a, cb)): k[r & (s & 8 > 0) & (w == 4)] = 2
    return k
def blur(z):
    p = np.pad(z, ((0, 0), (1, 1), (1, 1)), 'edge'); p = (p[:, :-2]+2*p[:, 1:-1]+p[:, 2:])/4; return (p[:, :, :-2]+2*p[:, :, 1:-1]+p[:, :, 2:])/4
# brilho, ceu e cor de cada tom; cru (posicao exata das linhas) e borrado (parecido para o olho)
EMB = np.array([[.95, 1.0, 0], [0, 0, 0], [.45, 0, 1], [.24, 0, 0], [.85, 0, 0]], np.float32)
def feat(P, cru=.6):
    z = EMB[np.asarray(P).reshape(-1, 8, 8)]; n = len(z); return np.concatenate([blur(z[..., 0]).reshape(n, -1), cru*z[..., 0].reshape(n, -1), .5*blur(z[..., 2]).reshape(n, -1), .5*cru*z[..., 2].reshape(n, -1), .6*z[..., 1].reshape(n, -1)], 1).astype(np.float32)
LUTV = np.array([[.5, 0, 0], [.2, 1, 0], [.35, 1, 0], [.85, 0, .3], [.1, 0, 0], [.9, 0, .3], [.2, 0, 1], [.9, -1, -1], [1, -1, 1], [.85, 0, .8], [.3, 0, 0], [.3, 0, 0], [.15, 0, 0], [.3, 0, 1], [.7, 0, .5], [.7, 0, .3]], np.float32)
def vfeat(M): M = M.reshape(-1, 8, 8); z = LUTV[M]; n = len(M); return np.concatenate([blur(z[..., i]).reshape(n, -1) for i in range(3)]+[.4*z[..., 0].reshape(n, -1), .22*((M == 10)-1.*(M == 11)).reshape(n, -1), .3*((M == 14)*1.-(M == 15)).reshape(n, -1)], 1).astype(np.float32)
LUTU = np.array([.5, .9, .1, .25, .15], np.float32)
def ufeat(M): M = M.reshape(-1, 3, 8); return np.concatenate([LUTU[M[:, :2]].reshape(len(M), -1)]+[g*(M[:, 2] & b > 0) for b, g in ((1, .22), (2, .22), (4, .3))], 1).astype(np.float32)
def frow(t): return 8*t+(4.0 if t else 5.5)            # 1a linha: 5.5 para o passo DP caber em 16 bits com sinal
def fgeom(t, tx, a):
    rc, sc = frow(t), 8*tx-124.0; ru, du = -np.sin(a*math.pi/128), np.cos(a*math.pi/128); p = EYE/rc*(F*du+sc*ru); return p, EYE/rc*ru, -p/rc
_rows = np.arange(4)[:, None]; _fr = np.array([frow(t) for t in range(4)])[:, None]
P0 = np.round(EYE/_fr*(F*np.cos(A256*math.pi/128)-124*-np.sin(A256*math.pi/128))*32768).astype(int)       # [linha][ang], 1/32768 celula
DP = np.round(EYE/_fr*8*-np.sin(A256*math.pi/128)*32768).astype(int)
assert abs(DP).max() < 32768, abs(DP).max()
def poses(n, seed=5):
    g = np.random.default_rng(seed); out = []
    while len(out) < n:
        x, y = g.uniform(1.5, 30.5, 2); r = .35
        if g.random() < .6: x, y = [(x, g.choice([6, 16, 26])+g.uniform(-1.6, 1.6)), (g.choice([6, 16, 26])+g.uniform(-1.6, 1.6), y)][g.integers(2)]
        if not SOLID[[int(y-r), int(y-r), int(y+r), int(y+r)], [int(x-r), int(x+r), int(x-r), int(x+r)]].any(): out.append((int(x*256), int(y*256), int(g.integers(256))))
    return out
def poses_jogo(n, seed=5):
    """metade ao acaso, metade como se joga: na rua, olhando quase ao longo dela"""
    g = np.random.default_rng(seed); out = poses(n//2, seed)
    while len(out) < n:
        c = g.choice([6, 16, 26])+g.uniform(-.9, .9); t = g.uniform(1.6, 30.4); a = int(g.integers(4))*64+int(np.clip(g.normal(0, 12), -32, 32)); x, y = (t, c) if round(a/64) % 2 == 0 else (c, t); out.append((int(x*256), int(y*256), a & 255))
    return out
import linhas
TYP = np.zeros(256, int); TYP[[2, 7, 12]] = 1; TYP[[3, 8, 13]] = 2          # par de celulas (14,15) e (16,17)
from treinar import build
def floor_codes(o, px, py, a):
    """linhas 0-3 -> codigos da lista 0 (pagina) e da lista 1 (indice): x e y, ou y e x conforme o setor da camera"""
    av = (a-64) & 255; res = []; x = np.arange(32); h = int(sector(a)); ax = ((px, a), (py, av))
    for l, (cam, i) in enumerate((ax[h], ax[1-h])):
        P = (P0[:, i, None]+DP[:, i, None]*x+(cam << 7)) & 0xffffff; res.append(o['code'][np.array(GROUPS)[:, None], l, TYP[P >> 16], o['cls'][:, :, i], P >> 8 & 255])
    return res
FLAT = 0x3fff                                          # tile de ceu: os 2 bytes iguais
def tile_chao(o, ch):
    """chave de linhas.chao -> numero do tile de chao"""
    if ch[0] == 'S': return 0
    if ch[0] == 'R': return 1
    if ch[0] == 1: return int(o['tb'][ch[1:]])
    if ch[0] == 2: return int(o['tx'][ch[1:]])
    q = int(o['tq'][ch[1], ch[2]]); return tile_chao(o, ch[3:]) if q < 0 else q
def frame_tiles(o, px, py, a):
    """[30, 32] tile e paleta; linhas 0-14 do livro de cima, 15-29 do de baixo"""
    tl = np.full((30, 32), FLAT); pl = np.full((30, 32), 3); book(o); pw, pf, pt = TP; nw = len(o['wl']); cs = columns(px, py, a); coln = np.array([o['vl'][c['s'], c['hl'], 15] if c else 0 for c in cs])
    A, B = floor_codes(o, px, py, a); f = np.zeros((15, 32), int); f[:4] = o['pf'][np.array(GROUPS)[:, None], A, B]
    for (t, x), ch in linhas.chao(px, py, a, coln).items(): f[t, x] = tile_chao(o, ch)
    tl[15:] = nw+f; pl[15:] = pf[f]
    for x, c in enumerate(cs):
        if c is None: continue
        q = SETS[c['s']]; cut = NU-NCUT+c['cut']-1 if c['cut'] else None; v = o['vl'][c['s'], c['hl']]; uc = o['ul'][c['d'], c['u']] if cut is None else cut
        for t in range(v[15]): tl[15+t, x] = o['pl'][q, v[t], uc]; pl[15+t, x] = c['pal'] | pw[tl[15+t, x]]
        v = o['vu'][c['var'], c['s'], c['L']]; uc = o['uu'][ULIST[c['s']], c['d'], c['u']] if cut is None else cut
        for t in range(v[15]): tl[14-t, x] = o['pu'][q, v[t], uc]; pl[14-t, x] = c['pal'] | pt[tl[14-t, x]]
    return tl, pl
BOOK = []; TP = []
def book(o):
    if not BOOK:
        for l in ([o['wu']], [o['wl'], o['tf']]): k = np.zeros((16384, 8, 8), np.uint8); b = np.concatenate(l); assert len(b) <= (16128 if len(l) == 1 else 16384), len(b); k[:len(b)] = encode(b, np.concatenate([comceu(l[0])]+[semfaixa(x) for x in l[1:]])); k[FLAT] = 3 if len(l) == 1 else 0; BOOK.append(k)
        TP[:] = [comceu(o['wl'])*3, np.where(semfaixa(o['tf']), 3, YEL), comceu(o['wu'])*3]
    return BOOK
def render(o, px, py, a):
    tl, pl = frame_tiles(o, px, py, a); up, lo = book(o); g = np.concatenate([up[tl[:15]], lo[tl[15:]]]).transpose(0, 2, 1, 3).reshape(240, 256); return np.array(PAL)[pl.repeat(8, 0).repeat(8, 1)*4+g]

# ============================ saida para o assembler ============================
B = dict(B_VL=0, B_VU=12, B_PL=36, B_PU=52, B_FP=76, B_UN=82, B_CLS=86, B_CODE=88, B_TB=96, B_TX=100, B_TQ=106, B_LN=110, B_DLF=111, B_DH=112, B_R=113, B_S=114, B_UL=115, B_UU=116, B_P=118, B_H=121, B_Y=122, B_X=123, B_CAR=124, B_MAN=125)
def main(out):
    o = build(f'{out}/vq.npz'); prg = np.zeros((121, 8192), np.uint8); up, lo = book(o); nw = len(o['wl'])
    c = np.zeros((65536, 8, 8), np.uint8); c[:16384] = lo; c[16384:32768] = up; ct, cf, bt = carro.build(); base = (nw+len(o['tf'])+255)//256*256; assert base+len(bt) <= 16384 and len(bt) <= 256; c[base:base+len(bt)] = bt; ob = objetos.build(f'{out}/obj.pkl')
    ut, ub = fundo.build(ob, f'{out}/fundo.pkl'); und = base+256; assert und+ut[..., 0, 0].size <= 16384; c[und:und+ut[..., 0, 0].size] = ut.reshape(-1, 8, 8); prg[B['B_UN']:B['B_UN']+4] = ub
    # paginas de 1 KB: 512 vazia, 516-517 carro dirigido, 518... personagem; 768... carros (3 cores)
    c[516*64:518*64] = ct[:128]; mp = ob['manchr'][0]; assert len(mp) <= 250; c[518*64:(518+len(mp))*64] = mp.reshape(-1, 8, 8); cp = ob['carchr']; nvp = cp.shape[1]; assert 3*nvp <= 256; c[768*64:(768+3*nvp)*64] = cp.reshape(-1, 8, 8); print('paginas livres para sprites:', 250-len(mp), '+', 256-3*nvp)
    open(f'{out}/chr.bin', 'wb').write(np.concatenate([np.packbits(c & 1, 2)[:, :, 0], np.packbits(c >> 1, 2)[:, :, 0]], 1).tobytes())
    def put(n, a): a = np.asarray(a).astype(int).ravel() & 255; assert len(a) % 8192 == 0, (n, len(a)); k = len(a)//8192; prg[n:n+k] = a.reshape(k, 8192)
    for n, v in ((B['B_VL'], o['vl']), (B['B_VU'], o['vu'])): v = v.copy(); v[..., :15] |= 0x80; put(n, v)
    def pairs(t, ex):                                   # pagina = codigo A; [B] = tile, [128+B] = ExRAM
        pg = np.zeros((len(t), 256), int); n = t.shape[1]; pg[:, :n] = t & 255; pg[:, 128:128+n] = t >> 8 | (ex[t] if np.ndim(ex) else ex); return pg
    def enche(a): a = np.asarray(a).astype(int).ravel(); return np.concatenate([a, np.zeros(-len(a) % 8192, int)])
    for q in range(NSET): put(B['B_PL']+2*q, pairs(o['pl'][q], TP[0]*64)); put(B['B_PU']+3*q, pairs(o['pu'][q], TP[2]*64))
    EX = np.concatenate([np.zeros(nw, int), TP[1]*64])  # tile de chao: pagina | paleta
    for g in range(NG):
        put(B['B_FP']+3*g, pairs(nw+o['pf'][g], EX)); k = np.zeros((2, 64, 256), int); k[:, :63] = o['code'][g].reshape(2, 63, 256) | 0x80; put(B['B_CODE']+4*g, k)
    put(B['B_CLS'], o['cls'][:, :, ::2].reshape(2, 2, 32, 128).transpose(0, 2, 1, 3))      # 2 linhas por banco, meia resolucao de angulo
    meia = lambda a, b: np.concatenate([a[:, :128] & 255, b[:, :128] & 255], 1)            # 2 tabelas de meia volta por pagina
    for n, a in (('B_DLF', meia(DD, DF)), ('B_DH', DD >> 8 | NEG*128), ('B_R', meia(RR, RR >> 8)), ('B_S', meia(SL, LR)), ('B_UL', o['ul']), ('B_UU', o['uu'])): put(B[n], a)
    k = np.zeros((32, 256), int)
    for r in range(4): k[r*5:r*5+5] = [P0[r] & 255, P0[r] >> 8 & 255, P0[r] >> 16 & 255, DP[r] & 255, DP[r] >> 8 & 255]
    put(B['B_P'], k)
    # linhas da rua: desenhos do meio-fio (pagina = inclinacao: codigo, tile, ExRAM), da faixa (tile, ExRAM) e das quinas
    N = linhas; n = nw+np.maximum(o['tb'], 0); ok = N.TC != 0; k = np.zeros((2, 2, N.NS, 256), int); k[..., :64] = N.TC; k[..., 64:128] = (n & 255)*ok; k[..., 128:192] = (n >> 8 | EX[n])*ok; put(B['B_TB'], enche(k))
    n = nw+np.maximum(o['tx'], 0); k = np.zeros((30, 6, 2, 128), int); q = n.transpose(0, 2, 1, 3).reshape(30, 6, 2, 64); ok = N.FXV.transpose(0, 2, 1, 3).reshape(30, 6, 2, 64); k[..., :64] = (q & 255)*ok; k[..., 64:] = (q >> 8 | EX[q])*ok
    for i in range(6): put(B['B_TX']+i, enche(k[i*5:i*5+5]))
    q = nw+np.maximum(o['tq'], 0); ok = o['tq'] >= 0; put(B['B_TQ'], np.concatenate([(q & 255)*ok, (q >> 8 | EX[q])*ok], 1)); assert (o['tf'][0] == 4).all() and (o['tf'][1] == 3).all() and nw >> 8 == nw+1 >> 8 and EX[nw] == EX[nw+1]
    k = np.zeros((32, 256), int); w = lambda i, a: k.__setitem__(slice(i, i+2), [a & 255, a >> 8 & 255]); w(0, abs(N.C1)); w(2, abs(N.C2)); k[4] = (N.C1 < 0)*128+(N.C2 < 0)*64+(N.SN < 0)*32; k[5] = N.ST; w(6, N.XV); w(8, abs(N.KQ)); k[9] |= (N.KQ < 0)*128; w(10, N.B0); w(12, N.BD); k[14] = N.LS; k[15] = N.LA
    k[16:20] = N.RECIP.reshape(4, 256) & 255; k[20:24] = N.RECIP.reshape(4, 256) >> 8; k[24] = N.WCL; k[25, :64], k[25, 64:128], k[25, 128:143] = N.SLT[0], N.SLT[1], N.LRW; k[26:32] = LOWH; put(B['B_LN'], k)
    open(f'{out}/prg.bin', 'wb').write(prg.tobytes())
    # vistas dos objetos: cabecalhos em paginas ($8000-$8bff), depois 1 byte por sprite.  Banco 0: carro, 1: personagem de perto, 2: de longe
    ex = np.zeros((3, 8192), np.uint8); g = lambda z: F*EYE/z; nv = (objetos.NPH+1)*objetos.MYAW
    for b, (vs, zs, k, zall) in enumerate(((ob['car'], objetos.ZCAR, 9, objetos.ZCAR), (ob['man'][:5*nv], objetos.ZMAN[:5], nv, objetos.ZMAN), (ob['man'][5*nv:], objetos.ZMAN[5:], nv, objetos.ZMAN))):
        at = 0xc00; assert len(vs) <= 256
        for i, v in enumerate(vs):
            r = bytes(v['rec']); ex[b, i:0x900:256] = [q & 255 for q in (at, 0x80+(at >> 8), len(r), v['pg']+(6 if b else 0), v['t'], round(g(zs[i//k])), v['nc'], v['ox'], v['oy'])]
            ex[b, at:at+len(r)] = np.frombuffer(r, np.uint8); at += len(r); assert at <= (0x1700 if b == 0 else 8192), at
        ex[b, 0x900:0xa00] = abs(np.log(hL(A256))[:, None]-np.log([g(z) for z in zall])).argmin(1); ex[b, 0xa00:0xb00] = np.minimum(255, np.round(hL(A256))); ex[b, 0xb00:0xc00] = np.round(np.arctan(A256/F)*128/math.pi)
    ex[0, 0x1700:0x2000] = np.concatenate([np.ravel(x) & 255 for x in (GRID, LOGZ, np.zeros(512, int), 0x80+DTAB)])             # vai para a PRG-RAM em $7000
    open(f'{out}/prgobj.bin', 'wb').write(ex.tobytes())
    def by(f, n, l):
        l = [int(x) & 255 for x in np.ravel(l)]; print(n+':', file=f)
        for i in range(0, len(l), 16): print('  .byte '+','.join(map(str, l[i:i+16])), file=f)
    with open(f'{out}/const.inc', 'w') as f:
        for k, n in B.items(): print(f'{k} = {n | 0x80}', file=f)
        x, y, a = START; print(f'STARTX = {int(x*256)}\nSTARTY = {int(y*256)}\nSTARTA = {a}\nCARX = {int(CAR[0]*256)}\nCARY = {int(CAR[1]*256)}\nCARA = {CAR[2]}\nDISTW = {round(carro.DIST*256)}\nFP1 = {objetos.FOOTPAL[1]}\nFP2 = {objetos.FOOTPAL[2]}\nNPH = {objetos.NPH}\nZMIN = {int(objetos.ZMAN[0]*256)}\nCUT0 = {NU-NCUT-1}\nOIT = {OIT}\nCHCAL = {nw & 255}\nCHRUA = {nw+1 & 255}\nCHEX = {nw >> 8 | EX[nw]}', file=f)
    with open(f'{out}/fixed.inc', 'w') as f:
        by(f, 'typ', 0xa0+21*TYP); by(f, 'setl', [(B['B_PL']+2*q) | 0x80 for q in SETS]); by(f, 'setu', [(B['B_PU']+3*q) | 0x80 for q in SETS]); by(f, 'invd', INVD); by(f, 'pal', PAL)
        by(f, 'fgrp', [(B['B_CODE']+4*g) | 0x80 for g in GROUPS]); by(f, 'fpbk', [(B['B_FP']+3*g) | 0x80 for g in GROUPS]); by(f, 'ppg', [0x80+r*5 for r in range(4)])
    with open(f'{out}/linhas.inc', 'w') as f:
        by(f, 'ctr', linhas.CTR); by(f, 'ulb', [(B['B_UU']+q) | 0x80 for q in ULIST]); by(f, 'txb', [(B['B_TX']+i//5) | 0x80 for i in range(30)]); by(f, 'txp', [0xa0+i % 5*6 for i in range(30)]); by(f, 'tbb', [i*linhas.NS for i in range(4)])
    with open(f'{out}/fixed.inc', 'a') as f:
        # transito: cruzamentos 0-8 em 6, 16, 26; direcoes 0 leste, 1 sul, 2 oeste, 3 norte; mao direita (faixa a 0.5 do centro)
        rr, rl = 2/math.pi, 4/math.pi; er, el = rr+.5, rl-.5; q = lambda l: np.round(np.array(l)*256).astype(int)
        fr, fl = (np.arange(32)+.5)/32*math.pi/2, (np.arange(64)+.5)/64*math.pi/2
        aa = q(np.concatenate([-er+rr*np.sin(fr), -el+rl*np.sin(fl)])); bb = q(np.concatenate([.5+rr-rr*np.cos(fr), .5-rl+rl*np.cos(fl)]))
        by(f, 'arcal', aa & 255); by(f, 'arcah', aa >> 8); by(f, 'arcbl', bb & 255); by(f, 'arcbh', bb >> 8)
    with open(f'{out}/extra.inc', 'w') as f:
        for i, pk in enumerate(([3, 1], [1, 2], [0, 1], [1, 1])):   # codigo (nibble alto) -> y, atributo: vermelho, personagem, taxi, prata
            by(f, f'yt{i}', [16*(c//len(pk)) for c in range(16)]); by(f, f'at{i}', [pk[c % len(pk)] for c in range(16)])
        assert list(objetos.KINDS['car']) == [3, 1] and list(objetos.KINDS['man']) == [1, 2]
        q = lambda l: np.round(np.array(l)*256).astype(int); er, el = 2/math.pi+.5, 4/math.pi-.5
        by(f, 'evl', q([0, er, el]) & 255); by(f, 'evh', q([0, er, el]) >> 8); by(f, 'crx', [6, 16, 26]*3); by(f, 'cry', [6]*3+[16]*3+[26]*3)
        by(f, 'okd', [0 <= k % 3+[1, 0, -1, 0][d] < 3 and 0 <= k//3+[0, 1, 0, -1][d] < 3 for k in range(9) for d in range(4)])
        T = [(7, 1, 9.0), (1, 3, 8.2), (4, 0, 5.5), (4, 2, 8.0), (0, 2, 5.0), (8, 1, 6.0), (6, 2, 4.5), (2, 0, 4.0), (3, 3, 7.0), (5, 3, 5.0)]
        by(f, 'tit', [t[0] for t in T]); by(f, 'tid', [t[1] for t in T]); by(f, 'tih', [int(t[2]) for t in T]); by(f, 'tiv', [118+(i*37) % 40 for i in range(len(T))])
        print(f'NT = {len(T)}\nNVP = {nvp}', file=f)
        by(f, 'offl', OFF & 255); by(f, 'offh', OFF >> 8); by(f, 'cosm', np.minimum(255, np.round(abs(np.cos(A256*math.pi/128))*256))); by(f, 'spal', carro.SPAL)
        sp = np.arange(32)*8+4; by(f, 'rate', np.round(np.minimum(np.where(sp > 190, 14, 16.8), sp*.106)))      # guinada por vblank conforme a velocidade
        per = np.round(1789773/16/(56+sp*.55)-1).astype(int); by(f, 'engl', per & 255); by(f, 'engh', per >> 8 | 8)
        by(f, 'uzg', [(und >> 8)+fundo.ZG[i//9] for i in range(fundo.NVIEW)]); print(f'NUV = {fundo.NVIEW}\nUNHI = {und >> 8}\nUNG = {fundo.NG}\nUNF = {fundo.UNF}', file=f)
        print(f'CTHI = {base >> 8}\nCTF = {carro.CTF[0]}\nDRVR = {carro.ROW0-15}\nCBODY = {carro.CARRO}\nBRAKE = {carro.BRAKE}\nREVL = {carro.REV}\nTAIL = {carro.SPAL[11]}', file=f)
        print('.segment "FIXED"', file=f)
        for i, q in enumerate(cf):                      # carro dirigido, por pose: sprites (y, tile, atributo, x), tiles de fundo (deslocamento, tile, ExRAM), caixas
            by(f, f'car{i}', [len(q['sp'])]+[v for x, y, t, p in q['sp'] for v in (y-1, t, p, x)]); by(f, f'cbg{i}', [len(q['bg'])]+[v for off, t in q['bg'] for v in (off, t)]); by(f, f'cbx{i}', q['box'])
        print('.segment "XCODE"', file=f)
        for n in ('car', 'cbg', 'cbx'): print(f'{n}lo:', *[f'  .byte <{n}{i}' for i in range(6)], f'{n}hi:', *[f'  .byte >{n}{i}' for i in range(6)], sep='\n', file=f)
    print('tiles: baixo', nw+len(o['tf']), 'cima', len(o['wu']))
if __name__ == "__main__": import genrua; genrua.main(sys.argv[1])
