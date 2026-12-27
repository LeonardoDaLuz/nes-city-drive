#!/usr/bin/env python3
"""Cena da rua (MMC5): cruzamento com 4 predios.  1 celula = 3.5 m = 1 faixa; posicoes em 8.8.
Sem espelho: 30 linhas de tiles.  Metade de cima e de baixo usam livros de 16384 tiles separados.
Parede: tile = par (codigo V: linhas horizontais, codigo U: linhas verticais).
Chao: par (codigo da coordenada x, codigo da coordenada y); o desenho e' funcao de (zona x, zona y)."""
import math, os, sys, time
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
HMN = 3.0; LSTEP = math.log(500/HMN)/255; hL = lambda L: HMN*np.exp(np.asarray(L, float)*LSTEP)
SMAG = [0, .1, .22, .36, .54, .76, 1.05, 1.42, 1.9, 2.6, 3.6, 5.2]      # inclinacao das linhas a 120 px do horizonte
SETS = [0, 0, 0, 1, 1, 1, 2, 2, 2, 3, 3, 3]; NSET = 8
NVL, NVU, NU, NCUT, ND = 64, 96, 128, 14, 32
GROUPS = [0, 0, 1, 1, 2, 2, 3, 3, 3, 4, 4, 5, 5, 5, 5]; NG = 6; NCLASS, NCODE = 21, [96, 128]
# setor da camera: o eixo mais alinhado com ela usa a lista 0 de codigos (pagina da tabela de pares), o outro a lista 1 (indice na pagina)
def sector(a): return (np.asarray(a)+32 >> 6) & 1
NTLOW, NTFLOOR, NTUP = 9900, 4180, 16100         # baixo: paredes + chao <= 14080 (sobram 9 paginas: carro dirigido e copias dos outros)
DMIN, DMAX = .0012, .3
_t, _a = np.meshgrid(np.arange(32), A256, indexing='ij'); _sc = (8*_t-124)/F
RX = np.cos(_a*math.pi/128)-_sc*np.sin(_a*math.pi/128); _ar = np.maximum(abs(RX), 1e-6)
DD = np.minimum(0x7fff, np.round(256/_ar)).astype(int); NEG = RX < 0
RR = np.round(_ar*32768).astype(int)
SL = abs(120*abs(np.sin(_a*math.pi/128))[..., None]/F/_ar[..., None]-np.array(SMAG)).argmin(2)
LR = np.clip(np.round(-np.log(_ar)/LSTEP)+13, 0, 255).astype(int)
DVAL = DMIN*(DMAX/DMIN)**(np.arange(ND)/(ND-1))
DTAB = np.clip(np.round(np.log(np.exp((np.arange(512)-13)*LSTEP)*HZ/hL(255)/F/DMIN)/math.log(DMAX/DMIN)*(ND-1)), 0, ND-1).astype(int)
def _log(sh): return np.clip(np.round(np.log(HZ/np.maximum((np.arange(256)+.5)*2**sh/256, 1e-3)/HMN)/LSTEP), 0, 255).astype(int)
LOGA, LOGB, LOGC = _log(1), _log(3), _log(5)
def zlog(z): return int(LOGA[z >> 1] if z < 512 else LOGB[z >> 3] if z < 2048 else LOGC[min(z >> 5, 255)])
INVD = np.minimum(255, np.round(16/DVAL/256)).astype(int)                 # px*16 por 1/256 de celula
CELLS = [int(v) for v in GRID.ravel()]
def columns(px, py, a):
    """por coluna: None (ceu) ou dict L, s, d, u, pal, var, cut (0 = inteira; 1-7 borda direita, 8-14 esquerda).  Igual ao 6502."""
    out = []; av = (a-64) & 255; xl, yl = px & 255, py & 255; m0 = (py >> 8)*32+(px >> 8)
    for tx in range(32):
        dx, dy, nx, ny = int(DD[tx, a]), int(DD[tx, av]), bool(NEG[tx, a]), bool(NEG[tx, av]); fx, fy = xl if nx else 255-xl, yl if ny else 255-yl
        sx, sy = (fx*(dx & 255) >> 8)+fx*(dx >> 8), (fy*(dy & 255) >> 8)+fy*(dy >> 8); m = m0
        while True:
            if sx < sy: m += -1 if nx else 1; z, ax = sx, 0; sx += dx
            else: m += -32 if ny else 32; z, ax = sy, 1; sy += dy
            v = CELLS[m]
            if v & 128: break
        if v == MISS: out.append(None); continue
        zh, zl = z >> 8, z & 255; R = int(RR[tx, av if ax == 0 else a]); rn = ny if ax == 0 else nx
        low = ((zh*(R & 255))+(zl*(R >> 8))+((zh*(R >> 8) & 255) << 8)) & 0xffff
        uf = (low >> 7) & 255; base = yl if ax == 0 else xl; u = (base-uf if rn else base+uf) & 255
        if (nx if ax == 0 else not ny): u ^= 255
        L = zlog(z); i = a if ax == 0 else av; neg = not ((i >= 128) ^ (nx if ax == 0 else ny))
        out.append(dict(L=L, s=int(SL[tx, i])+(12 if neg else 0), d=int(DTAB[255-L+int(LR[tx, i])]), u=u, pal=v >> 3 & 3 if ax == 0 else v & 3, var=v >> 2 & 1, cut=0))
    res = list(out)                                     # borda do predio contra o ceu, com precisao de pixel
    for x, c in enumerate(out):
        if c is None: continue
        for side, n, du in ((1, x+1, 255-c['u']), (0, x-1, c['u'])):
            if not 0 <= n < 32 or out[n] is not None: continue
            k = du*int(INVD[c['d']]) >> 4                # px do centro da coluna ate' a borda
            if k < 4: res[x] = dict(c, cut=(k+4 if side else 7+4-k))
            elif k > 4: res[n] = dict(c, cut=(min(k-4, 7) if side else 7+8-min(k-4, 7)))
    return res
# ------------------------------------------------------------------- texturas ------
# alturas em metros a partir do olho (1.65 m), em unidades do olho
E = carro.EYE; VIT0, VIT1, SIGN1 = (E-.5)/E, (2.7-E)/E, (3.35-E)/E; W0, PITCH, WA, WB = (3.9-E)/E, 3.0/E, .75/E, 2.25/E
FLOORS = [4, 6]; TOP = [W0+PITCH*n+.75/E for n in FLOORS]
CRS, CRSMIN = .42/E, 15.0                               # fiada de tijolo; altura (px) do olho a partir da qual aparece
def courses(w, h, e, var, k):
    """parede lisa (0) -> 10/11 fiadas alternadas (tracos), 12 friso.  var 0 tijolo, 1 placas com frisos"""
    per = np.where(var == 0, CRS, 2.4*CRS); q = w/per; f = q-np.floor(q); line = (f < np.maximum(.03/per, 1.05*e/per)) & (h > np.where(var == 0, CRSMIN, 11)); 
    return np.where((k == 0) & line, np.where(var == 0, 10+(np.floor(q) % 2).astype(int), 12), k)
def vlow(L, s, t):
    """0 parede, 1 janela, 2 janela parte de cima, 3 peitoril, 4 linha escura, 5 faixa clara, 6 vitrine, 7 chao, 8 ceu, 9 moldura da vitrine, 10-12 tijolo, 13 mercadoria, 14 toldo, 15 cornija"""
    L, s, t = (np.asarray(v).reshape(-1, 1, 1) for v in (L, s, t)); h = hL(L); T = np.array(SMAG)[s % 12]*np.where(s >= 12, -1, 1)/120
    r = 8*t+np.arange(8)[None, :, None]+.5; w = r/np.maximum(h*(1+T*XC[None, None, :]), .5); e = .5/h
    k = np.where(w < VIT0, 6, 0); k = np.where((w > .36) & (w < VIT0), 13, k); k = np.where(abs(w-VIT0) < np.maximum(.045, e), 9, k); k = courses(w, h, e, 0*s, k); k = np.where((w > 1-np.maximum(.05, 1.2*e)), 4, k); return np.where(w >= 1, 7, k).astype(np.uint8)
def vup(L, s, t, var):
    L, s, t, var = (np.asarray(v).reshape(-1, 1, 1) for v in (L, s, t, var)); h = hL(L); T = np.array(SMAG)[s % 12]*np.where(s >= 12, -1, 1)/120
    r = 8*t+7-np.arange(8)[None, :, None]+.5; w = r/np.maximum(h*(1+T*XC[None, None, :]), .5); e = .5/h; top = np.array(TOP)[var]
    f = (w-W0) % PITCH; k = np.where((f > WA) & (f < WB), np.where(f > WA+.55*(WB-WA), 2, 1), 0); k = np.where((f <= WA) & (f > WA-np.maximum(.09, 1.1*e)), 3, k)
    k = np.where((w < W0) | (w > top-.75/E), 0, k); k = courses(w, h, e, var, k)
    k = np.where(w < SIGN1, 14, k); k = np.where(abs(w-SIGN1) < np.maximum(.03, e), 4, k); k = np.where(w < VIT1, 6, k); k = np.where(abs(w-VIT1) < np.maximum(.03, e), 4, k)
    c = np.maximum(.22, 1.5*e); k = np.where(w > top-2*c, 15, k); k = np.where(w > top-c, 5, k); return np.where(w > top, 8, k).astype(np.uint8)
def umask(d, u):
    """[n][3][x]: linha das janelas / da vitrine / bits (1 junta A, 2 junta B, 4 listra).  0 parede, 1 moldura, 2 vidro, 3 vidro com persiana, 4 quina"""
    dd = DVAL[np.asarray(d)].reshape(-1, 1); q = (np.asarray(u).reshape(-1, 1)+.5)/256+XC[None, :]*dd; q = q-np.floor(q); hw = np.maximum(.012, .5*dd)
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
EMB = np.array([[.95, 1.0, 0], [0, 0, 0], [.45, 0, 1], [.24, 0, 0], [.85, 0, 0]], np.float32)      # brilho, ceu, cor
def blur(z):
    p = np.pad(z, ((0, 0), (1, 1), (1, 1)), 'edge'); p = (p[:, :-2]+2*p[:, 1:-1]+p[:, 2:])/4; return (p[:, :, :-2]+2*p[:, :, 1:-1]+p[:, :, 2:])/4
def tfeat(sky):
    def f(P):
        P = P.reshape(-1, 8, 8); n = len(P); z = EMB[P]; l = [blur(z[..., 0]).reshape(n, -1), .45*z[..., 0].reshape(n, -1), .5*blur(z[..., 2]).reshape(n, -1)]; return np.concatenate(l+([.6*z[..., 1].reshape(n, -1)] if sky else []), 1).astype(np.float32)
    return f
LUTV = np.array([[.5, 0, 0], [.2, 1, 0], [.35, 1, 0], [.85, 0, .3], [.1, 0, 0], [.9, 0, .3], [.2, 0, 1], [.9, -1, -1], [1, -1, 1], [.85, 0, .8], [.3, 0, 0], [.3, 0, 0], [.15, 0, 0], [.3, 0, 1], [.7, 0, .5], [.7, 0, .3]], np.float32)
def vfeat(M): M = M.reshape(-1, 8, 8); z = LUTV[M]; n = len(M); return np.concatenate([blur(z[..., i]).reshape(n, -1) for i in range(3)]+[.4*z[..., 0].reshape(n, -1), .22*((M == 10)-1.*(M == 11)).reshape(n, -1), .3*((M == 14)*1.-(M == 15)).reshape(n, -1)], 1).astype(np.float32)
LUTU = np.array([.5, .9, .1, .25, .15], np.float32)
def ufeat(M): M = M.reshape(-1, 3, 8); return np.concatenate([LUTU[M[:, :2]].reshape(len(M), -1)]+[g*(M[:, 2] & b > 0) for b, g in ((1, .22), (2, .22), (4, .3))], 1).astype(np.float32)
def ffeat(M):
    M = M.reshape(-1, 8, 8); c = M & 7; n = len(M); road = (c >= 3)*1.; bit = lambda b: (M & b > 0)*1.
    ax = (c == 4)*1.; m = [(1.3*road, 1), (1.1*ax, 1), (bit(8)*.3, 1), (.9*road, 0), (.9*ax, 0)]
    return np.concatenate([(blur(z) if b else z).reshape(n, -1) for z, b in m], 1).astype(np.float32)
def frow(t): return 8*t+(4.0 if t else 5.5)            # 1a linha: 5.5 para o passo DP caber em 16 bits com sinal
def fgeom(t, tx, a):
    rc, sc = frow(t), 8*tx-124.0; ru, du = -np.sin(a*math.pi/128), np.cos(a*math.pi/128); p = EYE/rc*(F*du+sc*ru); return p, EYE/rc*ru, -p/rc
_rows = np.arange(15)[:, None]
P0 = np.round(EYE/np.array([frow(t) for t in range(15)])[:, None]*(F*np.cos(A256*math.pi/128)-124*-np.sin(A256*math.pi/128))*32768).astype(int)       # [linha][ang], 1/32768 celula
DP = np.round(EYE/np.array([frow(t) for t in range(15)])[:, None]*8*-np.sin(A256*math.pi/128)*32768).astype(int)
assert abs(DP).max() < 32768, abs(DP).max()
def poses(n, seed=5):
    g = np.random.default_rng(seed); out = []
    while len(out) < n:
        x, y = g.uniform(1.5, 30.5, 2); r = .35
        if g.random() < .6: x, y = [(x, g.choice([6, 16, 26])+g.uniform(-1.6, 1.6)), (g.choice([6, 16, 26])+g.uniform(-1.6, 1.6), y)][g.integers(2)]
        if not SOLID[[int(y-r), int(y-r), int(y+r), int(y+r)], [int(x-r), int(x+r), int(x-r), int(x+r)]].any(): out.append((int(x*256), int(y*256), int(g.integers(256))))
    return out
def build(cache):
    if os.path.exists(cache): return dict(np.load(cache))
    t0 = time.time(); say = lambda *a: print(*a, f'{time.time()-t0:.0f}s', flush=True); ps = poses(2600); cols = [columns(*p) for p in ps]
    C = np.array([(c['L'] >> 1, c['s'], c['d'], c['u'], c['var']) for r in cols for c in r if c and not c['cut']]); say('poses', len(C)); Lc, S, D, U, VA = C.T
    hist = np.zeros((24, 128)); np.add.at(hist, (S, Lc), 1); hist = sum(np.roll(hist, k, 1) for k in range(-2, 3))/5+.03
    sets = np.array([SETS[s % 12]+(4 if s >= 12 else 0) for s in range(24)]); rows = np.arange(15)
    vl = np.zeros((24, 128, 16), int); vu = np.zeros((2, 24, 128, 16), int); bl = np.zeros((NSET, NVL, 8, 8), np.uint8); bu = np.zeros((NSET, NVU, 8, 8), np.uint8)
    for q in range(NSET):
        sl = np.nonzero(sets == q)[0]; SS, LL, TT = [m.ravel() for m in np.meshgrid(sl, np.arange(128), rows, indexing='ij')]
        M = vlow(2*LL+1, SS, TT); ok = (M != 7).any((1, 2)); rep, r = vq(M[ok].reshape(ok.sum(), -1), vfeat, hist[SS[ok], LL[ok]], NVL, 25); bl[q, :len(rep)] = rep.reshape(-1, 8, 8); vl[SS[ok], LL[ok], TT[ok]] = r; np.add.at(vl, (SS[ok], LL[ok], 15), 1)
        VV, SS, LL, TT = [m.ravel() for m in np.meshgrid(np.arange(2), sl, np.arange(128), rows, indexing='ij')]
        M = vup(2*LL+1, SS, TT, VV); ok = (M != 8).any((1, 2)); rep, r = vq(M[ok].reshape(ok.sum(), -1), vfeat, hist[SS[ok], LL[ok]], NVU, 25); bu[q, :len(rep)] = rep.reshape(-1, 8, 8); vu[VV[ok], SS[ok], LL[ok], TT[ok]] = r; np.add.at(vu, (VV[ok], SS[ok], LL[ok], 15), 1)
    say('codigos V'); DDc, UU = [m.ravel() for m in np.meshgrid(np.arange(ND), A256, indexing='ij')]; M = umask(DDc, UU); hd = np.bincount(D, minlength=ND)+20.
    ub, r = vq(M.reshape(len(M), -1), ufeat, hd[DDc], NU-NCUT, 30); ub = np.concatenate([np.pad(ub, ((0, NU-NCUT-len(ub)), (0, 0))).reshape(-1, 3, 8), CUTS]); ucode = r.reshape(ND, 256); uc = ucode[D, U]
    o = dict(vl=vl, vu=vu, ucode=ucode, sets=sets)
    def pairs(bk, nv, use, up, nt):
        cnt = np.zeros((NSET, nv, NU)); use(cnt); cnt[:, :, NU-NCUT:] = cnt.sum(2, keepdims=True)*.004; cnt = cnt+.3*cnt.sum(2, keepdims=True)*cnt.sum((0, 1))/cnt.sum()+.01
        q = np.argwhere(np.ones_like(cnt)); P = wcompose(bk[q[:, 0], q[:, 1]], ub[q[:, 2]], up); b, r = vq(P.reshape(len(P), -1), tfeat(True), cnt.ravel(), nt, 5); return b.reshape(-1, 8, 8), r.reshape(cnt.shape)
    def ul(cnt):
        for t in rows: ok = t < vl[S, Lc, 15]; np.add.at(cnt, (sets[S[ok]], vl[S[ok], Lc[ok], t], uc[ok]), 1)
    def uu(cnt):
        for t in rows: ok = t < vu[VA, S, Lc, 15]; np.add.at(cnt, (sets[S[ok]], vu[VA[ok], S[ok], Lc[ok], t], uc[ok]), 1)
    o['wl'], o['pl'] = pairs(bl, NVL, ul, False, NTLOW); say('parede de baixo', len(o['wl'])); o['wu'], o['pu'] = pairs(bu, NVU, uu, True, NTUP); say('parede de cima', len(o['wu']))
    cls = np.zeros((15, 32, 256), int); code = np.zeros((NG, 2, 3, NCLASS, 256), int); fb = np.zeros((NG, 2, max(NCODE), 8, 8), np.uint8); g = np.random.default_rng(3); KK = np.zeros((NG, 2, NCLASS, 2))
    for gi in range(NG):
        rw = [t for t in rows if GROUPS[t] == gi]
        for h in range(2):
            am = np.nonzero((sector(A256) == h) & (A256 % 2 == 0))[0]; tt, aa = np.meshgrid(np.arange(32), am, indexing='ij'); Q = [fgeom(t, tt, aa+.5) for t in rw]; X = np.concatenate([np.stack([x.ravel(), y.ravel()], 1) for _, x, y in Q]); sc = np.median(np.hypot(X[:, 0], X[:, 1])); Y = (np.arcsinh(X/sc)).astype(np.float32)
            K = Y[g.choice(len(Y), NCLASS, False)]
            for it in range(30):
                r, _ = nearest(Y, K)
                for j in range(NCLASS):
                    if (r == j).any(): K[j] = Y[r == j].mean(0)
            r, _ = nearest(Y, K); r3 = r.reshape(len(rw), 32, len(am)); K = np.sinh(K)*sc; KK[gi, h] = K; n = np.bincount(r, minlength=NCLASS)/len(r)
            for i, t in enumerate(rw): cls[t][:, am] = cls[t][:, am+1] = r3[i]
            ty, cl, ix = [m.ravel() for m in np.meshgrid(np.arange(3), np.arange(NCLASS), A256, indexing='ij')]; M = fmask(np.array([10, 14, 16])[ty]+(ix+.5)/128, K[cl, 0], K[cl, 1]); rd = (M & 7) >= 3; edge = rd.any((1, 2)) & ~rd.all((1, 2)) | ((M & 7) == 4).any((1, 2))
            rep, r = vq(M.reshape(len(M), -1), ffeat, n[cl]*np.array([1, 1.5, 1.5])[ty]*np.where(edge, 3, 1), NCODE[h], 30); fb[gi, h, :len(rep)] = rep.reshape(-1, 8, 8); code[gi, h] = r.reshape(3, NCLASS, 256)
    say('codigos do chao'); o.update(cls=cls, code=code, fb=fb, K=KK); cnt = np.zeros((NG, *NCODE))
    for p, cc in zip(ps, cols):
        A, B = floor_codes(o, *p); n = np.array([vl[c['s'], c['L'] >> 1, 15] if c else 0 for c in cc])
        for t in rows: x = n <= t; np.add.at(cnt[GROUPS[t]], (A[t, x], B[t, x]), 1)
    m = cnt.sum(2, keepdims=True)*cnt.sum(1, keepdims=True)/np.maximum(cnt.sum((1, 2), keepdims=True), 1); q = np.argwhere(np.ones_like(cnt)); P = fcompose(fb[q[:, 0], 0, q[:, 1]], fb[q[:, 0], 1, q[:, 2]])
    o['tf'], r = vq(P.reshape(len(P), -1), tfeat(False), (cnt+.4*m+.01).ravel(), NTFLOOR, 5); o['tf'] = o['tf'].reshape(-1, 8, 8); o['pf'] = r.reshape(cnt.shape); say('chao', len(o['tf'])); np.savez_compressed(cache, **o); return o
TYP = np.zeros(256, int); TYP[[2, 7, 12]] = 1; TYP[[3, 8, 13]] = 2          # par de celulas (14,15) e (16,17)
def floor_codes(o, px, py, a):
    """-> codigos da lista 0 (pagina) e da lista 1 (indice): x e y, ou y e x conforme o setor da camera"""
    av = (a-64) & 255; res = []; x = np.arange(32); h = int(sector(a)); ax = ((px, a), (py, av))
    for l, (cam, i) in enumerate((ax[h], ax[1-h])):
        P = (P0[:, i, None]+DP[:, i, None]*x+(cam << 7)) & 0xffffff; res.append(o['code'][np.array(GROUPS)[:, None], l, TYP[P >> 16], o['cls'][:, :, i], P >> 8 & 255])
    return res
FLAT = 0x3fff                                          # tile de ceu: os 2 bytes iguais
def frame_tiles(o, px, py, a):
    """[30, 32] tile e paleta; linhas 0-14 do livro de cima, 15-29 do de baixo"""
    tl = np.full((30, 32), FLAT); pl = np.full((30, 32), 3); book(o); pw, pf, pt = TP; A, B = floor_codes(o, px, py, a); tl[15:] = len(o['wl'])+o['pf'][np.array(GROUPS)[:, None], A, B]; pl[15:] = pf[tl[15:]-len(o['wl'])]
    for x, c in enumerate(columns(px, py, a)):
        if c is None: continue
        q = o['sets'][c['s']]; uc = NU-NCUT+c['cut']-1 if c['cut'] else o['ucode'][c['d'], c['u']]; v = o['vl'][c['s'], c['L'] >> 1]
        for t in range(v[15]): tl[15+t, x] = o['pl'][q, v[t], uc]; pl[15+t, x] = c['pal'] | pw[tl[15+t, x]]
        v = o['vu'][c['var'], c['s'], c['L'] >> 1]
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
B = dict(B_VL=0, B_VU=6, B_PL=18, B_PU=34, B_FP=58, B_UN=76, B_CLS=80, B_CODE=88, B_DL=113, B_DH=114, B_RL=115, B_RH=116, B_SL=117, B_LR=118, B_U=119, B_P=120, B_X=123, B_CAR=124, B_MAN=125)
def main(out):
    o = build(f'{out}/vq.npz'); prg = np.zeros((123, 8192), np.uint8); up, lo = book(o); nw = len(o['wl'])
    c = np.zeros((65536, 8, 8), np.uint8); c[:16384] = lo; c[16384:32768] = up; ct, cf, bt = carro.build(); base = (nw+len(o['tf'])+255)//256*256; assert base+len(bt) <= 16384 and len(bt) <= 256; c[base:base+len(bt)] = bt; ob = objetos.build(f'{out}/obj.pkl')
    ut, ub = fundo.build(ob, f'{out}/fundo.pkl'); und = base+256; assert und+ut[..., 0, 0].size <= 16384; c[und:und+ut[..., 0, 0].size] = ut.reshape(-1, 8, 8); prg[B['B_UN']:B['B_UN']+4] = ub
    # paginas de 1 KB: 512 vazia, 516-517 carro dirigido, 518... personagem; 768... carros (3 cores)
    c[516*64:518*64] = ct[:128]; mp = ob['manchr'][0]; assert len(mp) <= 250; c[518*64:(518+len(mp))*64] = mp.reshape(-1, 8, 8); cp = ob['carchr']; nvp = cp.shape[1]; assert 3*nvp <= 256; c[768*64:(768+3*nvp)*64] = cp.reshape(-1, 8, 8); print('paginas livres para sprites:', 250-len(mp), '+', 256-3*nvp)
    open(f'{out}/chr.bin', 'wb').write(np.concatenate([np.packbits(c & 1, 2)[:, :, 0], np.packbits(c >> 1, 2)[:, :, 0]], 1).tobytes())
    def put(n, a): a = np.asarray(a).astype(int).ravel() & 255; assert len(a) % 8192 == 0, (n, len(a)); k = len(a)//8192; prg[n:n+k] = a.reshape(k, 8192)
    for n, v in ((B['B_VL'], o['vl']), (B['B_VU'], o['vu'])): v = v.copy(); v[..., :15] |= 0x80; put(n, v)
    def pairs(t, ex):                                   # pagina = codigo A; [B] = tile, [128+B] = ExRAM
        pg = np.zeros((len(t), 256), int); n = t.shape[1]; pg[:, :n] = t & 255; pg[:, 128:128+n] = t >> 8 | (ex[t] if np.ndim(ex) else ex); return pg
    for q in range(NSET): put(B['B_PL']+2*q, pairs(o['pl'][q], TP[0]*64)); put(B['B_PU']+3*q, pairs(o['pu'][q], TP[2]*64))
    for g in range(NG):
        put(B['B_FP']+3*g, pairs(nw+o['pf'][g], np.concatenate([np.zeros(nw, int), TP[1]*64]))); k = np.zeros((2, 64, 256), int); k[:, :63] = o['code'][g].reshape(2, 63, 256) | 0x80; put(B['B_CODE']+4*g, k)
    k = np.zeros((16, 32, 128), int); k[:15] = o['cls'][:, :, ::2]; put(B['B_CLS'], k.reshape(8, 2, 32, 128).transpose(0, 2, 1, 3))      # 2 linhas por banco, meia resolucao de angulo
    for n, a in (('B_DL', DD & 255), ('B_DH', DD >> 8 | NEG*128), ('B_RL', RR & 255), ('B_RH', RR >> 8), ('B_SL', SL), ('B_LR', LR), ('B_U', o['ucode'])): put(B[n], a)
    k = np.zeros((3, 32, 256), int)
    for r in range(15): k[r//6, r % 6*5:r % 6*5+5] = [P0[r] & 255, P0[r] >> 8 & 255, P0[r] >> 16 & 255, DP[r] & 255, DP[r] >> 8 & 255]
    put(B['B_P'], k); open(f'{out}/prg.bin', 'wb').write(prg.tobytes())
    # vistas dos objetos: cabecalhos em paginas ($8000-$8bff), depois 1 byte por sprite.  Banco 0: carro, 1: personagem de perto, 2: de longe
    ex = np.zeros((3, 8192), np.uint8); g = lambda z: F*EYE/z; nv = (objetos.NPH+1)*objetos.MYAW
    for b, (vs, zs, k, zall) in enumerate(((ob['car'], objetos.ZCAR, 9, objetos.ZCAR), (ob['man'][:5*nv], objetos.ZMAN[:5], nv, objetos.ZMAN), (ob['man'][5*nv:], objetos.ZMAN[5:], nv, objetos.ZMAN))):
        at = 0xc00; assert len(vs) <= 256
        for i, v in enumerate(vs):
            r = bytes(v['rec']); ex[b, i:0x900:256] = [q & 255 for q in (at, 0x80+(at >> 8), len(r), v['pg']+(6 if b else 0), v['t'], round(g(zs[i//k])), v['nc'], v['ox'], v['oy'])]
            ex[b, at:at+len(r)] = np.frombuffer(r, np.uint8); at += len(r); assert at <= (0x1700 if b == 0 else 8192), at
        ex[b, 0x900:0xa00] = abs(np.log(hL(A256))[:, None]-np.log([g(z) for z in zall])).argmin(1); ex[b, 0xa00:0xb00] = np.minimum(255, np.round(hL(A256))); ex[b, 0xb00:0xc00] = np.round(np.arctan(A256/F)*128/math.pi)
    ex[0, 0x1700:0x2000] = np.concatenate([np.ravel(x) & 255 for x in (GRID, LOGA, LOGB, LOGC, 0xc0+DTAB)])             # vai para a PRG-RAM em $7000
    open(f'{out}/prgobj.bin', 'wb').write(ex.tobytes())
    def by(f, n, l):
        l = [int(x) & 255 for x in np.ravel(l)]; print(n+':', file=f)
        for i in range(0, len(l), 16): print('  .byte '+','.join(map(str, l[i:i+16])), file=f)
    with open(f'{out}/const.inc', 'w') as f:
        for k, n in B.items(): print(f'{k} = {n | 0x80}', file=f)
        x, y, a = START; print(f'STARTX = {int(x*256)}\nSTARTY = {int(y*256)}\nSTARTA = {a}\nCARX = {int(CAR[0]*256)}\nCARY = {int(CAR[1]*256)}\nCARA = {CAR[2]}\nDISTW = {round(carro.DIST*256)}\nFP1 = {objetos.FOOTPAL[1]}\nFP2 = {objetos.FOOTPAL[2]}\nNPH = {objetos.NPH}\nZMIN = {int(objetos.ZMAN[0]*256)}\nCUT0 = {NU-NCUT-1}', file=f)
    with open(f'{out}/fixed.inc', 'w') as f:
        by(f, 'typ', 0xa0+21*TYP); by(f, 'setl', [(B['B_PL']+2*q) | 0x80 for q in o['sets']]); by(f, 'setu', [(B['B_PU']+3*q) | 0x80 for q in o['sets']]); by(f, 'invd', INVD); by(f, 'pal', PAL)
        by(f, 'fgrp', [(B['B_CODE']+4*g) | 0x80 for g in GROUPS]); by(f, 'fpbk', [(B['B_FP']+3*g) | 0x80 for g in GROUPS]); by(f, 'pbk', [(B['B_P']+r//6) | 0x80 for r in range(15)]); by(f, 'ppg', [0x80+r % 6*5 for r in range(15)])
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
if __name__ == '__main__': main(sys.argv[1])
