"""Linhas da rua como retas na tela (linhas de tiles 4 a 14): meio-fio e faixa.  As contas sao as mesmas do 6502 (inteiros).
X no chao = cam + EYE/r*(F cos - s sen); a linha X = c vira r = r0 + n*s (deitada, |n| <= 1) ou s = xv + m*r (em pe', |m| <= 1), exata na tela toda.
So' cabe uma rua (3 linhas) por eixo a menos de 4 celulas: e' o alcance da linha de tiles 4 para baixo."""
import math
import numpy as np
import genrua as G
T0 = 4                                                   # primeira linha de tiles desenhada por retas
A = np.arange(256)*math.pi/128; SN, CS = np.sin(A), np.cos(A); _s = np.maximum(abs(SN), 1e-9)
CTR = np.array([min((6, 16, 26), key=lambda c: abs(c-x-.5)) for x in range(32)])
RECIP = np.array([0]*96+[round(2**22/d) for d in range(96, 1024)])
C1 = np.round(G.EYE*16384*(G.F*CS+124*SN)/64).astype(int)                 # v0 = C1*R >> 16 (1/64 px)
C2 = np.round(-8*G.EYE*16384*SN/64).astype(int)                           # passo por coluna = C2*R >> 8 (1/16384 px)
ST = np.where(abs(SN) > .5, np.floor(G.EYE*256*abs(SN)), 0).astype(int)     # |dc| ate' aqui: em pe'
XV = np.round(64*(128+G.F*np.clip(CS/np.where(SN == 0, 1e-9, SN), -2, 2))).astype(int); KQ = np.where(ST > 0, np.round(-8*64/256/G.EYE/np.where(SN == 0, 1, SN)*256), 0).astype(int)
B0 = np.round(4096*G.EYE/120*(G.F*CS+124*SN)).astype(int); BD = np.round(-4096*G.EYE/120*8*SN).astype(int)      # X na borda de baixo da tela, 1/4096 celula
NS, NSB, NW = 31, 15, 12; SLT = [np.round((np.arange(64)+.5-32)/32*k+k).clip(0, 2*k).astype(int) for k in (15, 7)];  WID = np.array([1., 1.5, 2.1, 2.8, 3.6, 4.6, 5.7, 7., 8.5, 10., 11.8, 14.])
def linhas(cam, i):
    """-> [(deitada?, tipo k, dcu, v0 (1/64 px, com 8 bits a mais), passo)]"""
    out = []; c = CTR[cam >> 8]
    for k in (0, -1, 1):
        d = int((c+k)*256-cam); ad = abs(d)
        if ad >= 1024: continue
        if ST[i] and ad <= ST[i]: st = int(KQ[i])*d; out.append((0, k, d, (int(XV[i]) << 8)+(st >> 1)+T0*st, st))
        elif ad >= 96:
            R = int(RECIP[ad]); g = 1 if d > 0 else -1; sg = lambda C: g*(1 if C >= 0 else -1); v0 = sg(C1[i])*(abs(int(C1[i]))*R >> 16); st = sg(C2[i])*(abs(int(C2[i]))*R >> 8); out.append((1, k, d, v0 << 8, st))
    return out
def estado(cam, i):
    """rua (1) ou calcada (0) na borda de baixo da tela, por coluna"""
    x = (cam << 4)-(int(CTR[cam >> 8]) << 12)+B0[i]+BD[i]*np.arange(32); return ((x+4096 & 0xffff) < 8192).astype(int)
XJ = np.arange(8)-3.5; YI = np.arange(8)+.5
def borda(deitada, sl, off, pos):
    """tile do meio-fio: sl 0-31 (inclinacao -1..1), off 0-63 (posicao -4..12 px), pos 1 = rua depois da linha (embaixo / 'a direita)"""
    m = sl/15-1; o = (off+.5)/4-4; d = YI[:, None]-(o+m*XJ[None]) if deitada else XJ[None]+4-(o+m*(YI[:, None]-4)); return np.where((d > 0) == bool(pos), 3, 4).astype(np.uint8)*np.ones((8, 8), np.uint8)
def faixa(deitada, w, sl, off):
    m = sl/7-1; o = (off+.5)/2-12; e = max(WID[w], 1.1*math.hypot(1, m))/2; d = YI[:, None]-(o+m*XJ[None]) if deitada else XJ[None]+4-(o+m*(YI[:, None]-4)); return np.where(abs(d) < e, 2, 3).astype(np.uint8)
LA = np.round(32*np.log(.09*256/np.maximum(np.arange(256)*4+2, 90))).astype(int)+80; LS = np.round(32*np.log(.09/G.EYE/np.maximum(abs(SN), .4))).astype(int)+80; LRW = np.round(32*np.log(8*np.arange(15)+4)).astype(int)
WCL = abs(np.log(WID)[None]-((np.arange(256)-80)/32)[:, None]).argmin(1)
def largura(deitada, d, i, t): return int(WCL[min(255, max(0, (LA[abs(d) >> 2] if deitada else LS[i])+LRW[t]))])
def tabela_c():
    """codigo grosso de cada borda [deitada][pos][sl][off]: 0 = nao passa no tile; bit 7 = rua no meio da borda de cima; bits 0-6 = jeito, para as quinas"""
    c = np.zeros((2, 2, NS, 64), int)
    for e in (0, 1):
        for p in (0, 1):
            for sl in range(NS):
                for off in range(64):
                    b = borda(e, sl, off, p); main = 16 <= off < 48; m = sl/15-1; o = (off+.5)/4-4
                    if not main and len(np.unique(b)) == 1: continue
                    top = (0 > o)if e else (4 > o-4*m); q = (e*64+p*32+(sl*4//31)*8+(off >> 3)); c[e, p, sl, off] = (int(top == bool(p)) << 7) | max(q, 1)
    return c
TC = tabela_c()
BORDA = np.array([[[[borda(e, sl, off, p) for off in range(64)] for sl in range(NS)] for p in (0, 1)] for e in (0, 1)]); FAIXA = np.array([[[[faixa(e, w, sl, off) for off in range(64)] for sl in range(NSB)] for w in range(NW)] for e in (0, 1)])
def camada(cam, i, coln, reg):
    """percorre as linhas de um eixo.  reg(t, x, c, chave) recebe cada tile tocado"""
    for e, k, d, v, st in linhas(cam, i):
        sl = min(63, max(0, ((st >> 8)+512) >> 4)); sb = int(SLT[1][sl]); sl = int(SLT[0][sl]); pos = int((d < 0) == (k == -1)) if e else int((k == -1) == (SN[i] < 0))
        for q in range(32 if e else 15-T0):
            u = (v >> 8); a = u >> 9; f = u & 511; v += st                      # tile e posicao dentro dele (1/64 px)
            if k == 0: o = (f >> 5)+24; L = [(a, o), (a-1, o+16), (a+1, o-16)]
            else: o = (f >> 4)+16; L = [(a, o), (a-1, o+32) if f < 256 else (a+1, o-32)]
            for z, o in L:
                t, x = (z, q) if e else (q+T0, z)
                if not (T0 <= t <= 14 and 0 <= x < 32) or t < coln[x] or not 0 <= o < 64: continue
                if k == 0:
                    ch = (2, e, largura(e, d, i, t), sb, o)
                    if FXV[ch[1:]]: reg(t, x, 0x80, ch)
                elif TC[e, pos, sl, o]: reg(t, x, int(TC[e, pos, sl, o]), (1, e, pos, sl, o))
FXV = (FAIXA == 2).any((-1, -2))
def chao(px, py, a, coln, quina=None):
    """tiles do chao [11, 32] -> chave: ('S',), ('R',), (1, borda...), (2, faixa...) ou (3, ca, cb)"""
    av = (a-64) & 255; h = int(G.sector(a)); ax = ((px, a), (py, av)); C = np.zeros((2, 15, 32), int); K = {}
    for l, (cam, i) in enumerate((ax[h], ax[1-h])):
        def reg(t, x, c, ch):
            if ch[0] == 2 and C[l, t, x] not in (0, 0x80): return
            if ch[0] == 2 or not C[1-l, t, x]: K[t, x] = ch
            C[l, t, x] = c
        camada(cam, i, coln, reg)
    S = [estado(*ax[h]), estado(*ax[1-h])]; out = {}
    for t in range(14, T0-1, -1):
        for x in range(32):
            if t < coln[x]: continue
            c = C[:, t, x]; s = [S[0][x], S[1][x]]
            if c[0] and c[1]: ch = (3, c[0] & 127, c[1] & 127)+K[t, x]
            elif c[0]: ch = K[t, x] if not s[1] else ('R',)
            elif c[1]: ch = K[t, x] if not s[0] else ('R',)
            else: ch = ('R',) if s[0] | s[1] else ('S',)
            for l in (0, 1):
                if c[l]: S[l][x] = c[l] >> 7
            out[t, x] = ch
    return out
