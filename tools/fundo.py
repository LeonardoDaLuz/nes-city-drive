"""Copia dos carros em tiles de fundo, para os sprites que piscam: o MMC5 le os tiles da ROM, entao a CPU nao desenha pixels, escolhe tiles prontos.
Cada vista e' cortada na grade de 8x8 em 4 deslocamentos em x (2 px) e 2 em y (4 px), sobre o asfalto, nas cores mais proximas das paletas do cenario.
Tile i^128 = tile i espelhado; 127 e 255 = nao desenha.  Os mesmos indices valem para os 2 jogos de paginas: vermelho/taxi (so' muda a paleta) e prata."""
import os, pickle, sys
import numpy as np
import carro, objetos
from vqlib import vq
NZ = 7; ZG = [0, 1, 2, 2, 3, 3, 3]; NG = 4; NVIEW = NZ*9; COVER = .45  # tamanhos com copia, grupo de tiles de cada tamanho
PK = [[3, 1], [0, 1], [1, 1]]; ROAD = 2; UNF = 104                # asfalto; tiles UNF..126: vidro, na paleta da rua e do ceu
# indices iguais para vermelho e taxi: 0 preto, 1 lataria, 2 asfalto, 3 claro; 4 = vidro azul, que so' existe na paleta da rua.  Prata: 1 lataria clara
NEAR = [{0x0f: 0, carro.CARRO: 1, 0x2d: 2, 0x10: 3, carro.CEU: 4}, {0x0f: 0, carro.TAXI: 1, 0x2d: 2, 0x10: 3, carro.CEU: 4}, {0x0f: 0, 0x10: 1, 0x2d: 2}]
def view(ob, v, var):
    """indices de fundo (255 = transparente) na tela 256x256 com o centro do carro em x = 128"""
    im = np.full((272, 272), 255, np.uint8); T = ob['carchr'][var].reshape(-1, 16, 8)[v['pg']*32+v['t']:]
    for i, q in enumerate(v['rec']):
        x, y, p = 128+v['ox']+8*(q & 15), v['oy']+(q >> 4)//2*16+1, PK[var][(q >> 4) % 2]; g = T[i]; c = np.array([255]+[NEAR[var].get(carro.SPAL[p*4+j], 1) for j in (1, 2, 3)], np.uint8)[g]; w = im[y:y+16, x:x+8]; w[...] = np.where(w == 255, c, w)
    return im
def feat(P):
    P = P.reshape(len(P), 2, 8, 8); f = []
    for v, k in enumerate((1.0, .7)):
        for c, g in ((0, 1.0), (1, 1.0), (2, 1.0), (3, 1.0)):
            z = (P[:, v] == c)*g*k; p = np.pad(z, ((0, 0), (1, 1), (1, 1)), 'edge'); p = (p[:, :-2]+2*p[:, 1:-1]+p[:, 2:])/4; f.append(((p[:, :, :-2]+2*p[:, :, 1:-1]+p[:, :, 2:])/4).reshape(len(P), -1))
    return np.concatenate(f, 1).astype(np.float32)
def build(ob, cache):
    if os.path.exists(cache): return pickle.load(open(cache, 'rb'))
    cells = [[] for _ in range(NG)]; recs = {}
    for i in range(NVIEW):
        V = np.stack([view(ob, ob['car'][i], k) for k in range(3)]); assert (V[0] == V[1]).all(); V = V[[0, 2]]
        for sx in range(4):
            for sy in range(2):
                fx, fy = 2*sx, 4*sy; A = V[:, fy:fy+264, fx:fx+264].reshape(2, 33, 8, 33, 8).transpose(1, 3, 0, 2, 4); op = (A[:, :, 0] != 255).mean((2, 3)); ok = op >= COVER
                r, c = np.nonzero(ok); r0, r1, c0, c1 = r.min(), r.max()+1, c.min(), c.max()+1; g = np.full((r1-r0, c1-c0), -1)
                for a, b in zip(r, c): g[a-r0, b-c0] = len(cells[ZG[i//9]]); cells[ZG[i//9]].append(np.where(A[a, b] == 255, ROAD, A[a, b]))
                recs[i, sx, sy] = (r0, c0-16, g)
    tiles, idx = np.zeros((2, NG, 256, 8, 8), np.uint8), []
    for q in range(NG):                                  # metade da biblioteca; a outra metade e' o espelho.  Entram os desenhos e seus espelhos
        P = np.array(cells[q]); n = len(P); fl = (P[:, 0] == 4).sum((1, 2)) > (P[:, 0] == 1).sum((1, 2)); A = P[:, 0]
        P[:, 0] = np.where(fl[:, None, None], np.array([0, 2, 2, 1, 3])[A], np.array([0, 1, 2, 3, 3])[A])      # vidro: com a paleta da rua; senao vira o claro, de brilho parecido
        M = P[..., ::-1]; w = np.arange(1, 129)**2; sw = M.reshape(n, -1).astype(int) @ w < P.reshape(n, -1).astype(int) @ w; C = np.where(sw[:, None, None, None], M, P); L = np.zeros((256, 2, 8, 8), np.uint8); r = np.zeros(n, int)
        for m, at, k in ((~fl, 0, UNF), (fl, UNF, 127-UNF)):
            if not m.any(): continue
            b, z = vq(C[m].reshape(m.sum(), -1), feat, np.ones(m.sum()), k, 30); b = b.reshape(-1, 2, 8, 8); L[at:at+len(b)] = b; L[128+at:128+at+len(b)] = b[..., ::-1]; r[m] = z+at
        tiles[:, q] = L.transpose(1, 0, 2, 3); idx.append(np.where(sw, r+128, r)); print('copia dos carros: grupo', q, n, 'celulas,', round(100*fl.mean()), '%% com vidro; pixels diferentes %.1f%%' % (100*(L[idx[q]] != P).mean()))
    bk = np.zeros((4, 8192), np.uint8)
    for sx in range(4):                                  # banco = sx.  Paginas 0/1: ponteiros [sy*64+vista]; registro: linha, coluna (com sinal), altura, largura, indices
        at = 512
        for sy in range(2):
            for i in range(NVIEW):
                r0, c0, g = recs[i, sx, sy]; t = idx[ZG[i//9]]; w = np.where(g < 0, 127, t[g]).astype(np.uint8); d = bytes([r0, c0 & 255, *g.shape])+w.tobytes(); assert at+len(d) <= 8192, (sx, i, at)
                bk[sx, sy*64+i], bk[sx, 256+sy*64+i] = at & 255, 0xa0+(at >> 8); bk[sx, at:at+len(d)] = np.frombuffer(d, np.uint8); at += len(d)
        print('banco', sx, at, 'bytes')
    pickle.dump((tiles, bk), open(cache, 'wb')); return tiles, bk
