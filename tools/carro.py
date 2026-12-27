"""Carrinho visto por tras (modelo 3D simples, arte original) -> sprites 8x16.  3 poses: reto, virando pouco, virando muito."""
import math, os
import numpy as np
CEU, CARRO, TAXI = 0x21, 0x16, 0x27                      # ceu e vidro; carro do jogador e predio vermelho; taxi, predio laranja e faixa da rua
# a cor comum (indice 0) e' o preto.  0 vermelho, 1 laranja, 2 marrom: cor, asfalto, claro (as copias dos carros saem exatas); 3 rua e ceu: claro, asfalto, ceu
BGPALS = [0x0f, CARRO, 0x2d, 0x10,  0x0f, TAXI, 0x2d, 0x10,  0x0f, 0x07, 0x2d, 0x10,  0x0f, 0x10, 0x2d, CEU]
SPAL = [0x0f, 0x0f, TAXI, CEU,  0x0f, 0x0f, 0x2d, 0x10,  0x0f, 0x0f, CARRO, 0x06,  0x0f, 0x0f, CARRO, CEU]     # taxi com vidro; cromado, pneu e prata; lanterna; carro do jogador com vidro
BRAKE, REV = 0x26, 0x30                                  # cor da lanterna ao frear / de re'
YAW = [0, 7, 14]; F, EYE = 176.0, 2.4; Z0, LEN = 5.5, 2.8; DIST = (Z0+LEN/2)/3.5       # metros; DIST = camera ate' o centro do carro, em celulas.  EYE alto espalha os carros na vertical: menos sprites na mesma linha
K, R, H, G, C, L, V = 1, 2, 3, 4, 5, 6, 7                # preto, vermelho, claro, cinza, cromado, lanterna, vidro
def quads():
    """[4 pontos (x direita, y altura, z frente)], cor"""
    q = []; w = .8
    def box(x0, x1, y0, y1, z0, z1, c, ct=None, tx=0, tz0=0, tz1=0):       # topo afunilado
        a = [(x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1)]; b = [(x0+tx, y1, z0+tz0), (x1-tx, y1, z0+tz0), (x1-tx, y1, z1-tz1), (x0+tx, y1, z1-tz1)]
        q.append((b, ct or c)); [q.append(([a[i], a[(i+1) % 4], b[(i+1) % 4], b[i]], c)) for i in range(4)]
    l = LEN/2
    for s in (-1, 1):
        for z in (-l+.5, l-.55): box(s*.78-.11, s*.78+.11, 0, .56, z-.28, z+.28, K); box(s*.89-.005, s*.89+.005, .16, .4, z-.12, z+.12, G)
    box(-w, w, .2, .78, -l, l, R, H, .03, .03, .05); box(-w-.02, w+.02, .2, .36, -l-.06, -l+.1, G, C); box(-w+.06, w-.06, .78, 1.38, -l+.3, l-.95, R, H, .13, .28, .3)
    def rear(x0, x1, y0, y1, c, e=.02): z = lambda y: -l+.03*(y-.2)/.58-e; q.append(([(x0, y0, z(y0)), (x1, y0, z(y0)), (x1, y1, z(y1)), (x0, y1, z(y1))], c))
    rear(-.79, .79, .755, .785, K); rear(-.79, .79, .37, .40, K)
    for s in (-1, 1): a, b = sorted((s*.76, s*.47)); rear(a, b, .47, .70, K); rear(a+.03, b-.03, .50, .67, L, .03)
    rear(-.27, .27, .44, .68, K); rear(-.23, .23, .47, .65, C, .03); rear(-.16, .16, .54, .57, K, .04)
    zc = lambda y: -l+.3+.28*(y-.78)/.6-.02; wx = lambda y: .74-.13*(y-.78)/.6
    q.append(([(s*(wx(y)-m), y, zc(y)-e) for s, y, m, e in ((-1, .85, .06, 0), (1, .85, .06, 0), (1, 1.30, .06, 0), (-1, 1.30, .06, 0))], K)); q.append(([(s*(wx(y)-.1), y, zc(y)-.02) for s, y in ((-1, .89), (1, .89), (1, 1.26), (-1, 1.26))], V))
    q.append(([(-.42, .89, zc(.89)-.03), (-.30, .89, zc(.89)-.03), (-.06, 1.26, zc(1.26)-.03), (-.18, 1.26, zc(1.26)-.03)], C))
    for s in (-1, 1):                                    # vidros laterais
        sx = lambda y: s*(.74-.13*(y-.78)/.6+.015); q.append(([(sx(.87), .87, -l+.5), (sx(.87), .87, l-1.12), (sx(1.28), 1.28, l-1.3), (sx(1.28), 1.28, -l+.66)], K)); q.append(([(s*.01+sx(.9), .9, -l+.56), (s*.01+sx(.9), .9, l-1.2), (s*.01+sx(1.25), 1.25, l-1.34), (s*.01+sx(1.25), 1.25, -l+.7)], V))
    q.append(([(-.9, .01, -l-.1), (.9, .01, -l-.1), (.9, .01, l), (-.9, .01, l)], K)); return q
def raster(yaw, ss=4):
    W, HH = 96*ss, 96*ss; img = np.zeros((HH, W), int); zb = np.full((HH, W), 1e9); a = math.radians(yaw); ca, sa = math.cos(a), math.sin(a); yy, xx = np.mgrid[:HH, :W]; X, Y = (xx+.5)/ss-48, (yy+.5)/ss
    for pts, c in quads():
        P = np.array([(x*ca+z*sa, y, -x*sa+z*ca+Z0+LEN/2) for x, y, z in pts]); s = np.array([(F*x/z, F*(EYE-y)/z) for x, y, z in P])
        for t in ((0, 1, 2), (0, 2, 3)):
            (x0, y0), (x1, y1), (x2, y2) = s[list(t)]; d = (x1-x0)*(y2-y0)-(x2-x0)*(y1-y0)
            if abs(d) < 1e-9: continue
            b = ((X-x0)*(y2-y0)-(x2-x0)*(Y-y0))/d; g = ((x1-x0)*(Y-y0)-(X-x0)*(y1-y0))/d; iz = (1-b-g)/P[t[0]][2]+b/P[t[1]][2]+g/P[t[2]][2]; m = (b >= 0) & (g >= 0) & (b+g <= 1); z = np.where(m, 1/np.where(m, iz, 1), 1e9); n = z < zb-1e-6; zb[n] = z[n]; img[n] = c
    o = np.zeros((96, 96), int); B = img.reshape(96, ss, 96, ss).transpose(0, 2, 1, 3).reshape(96, 96, -1); cnt = np.stack([(B == c).sum(2) for c in range(8)], 2).astype(float); cnt[:, :, L] *= 1.2; o = cnt.argmax(2)
    e = np.pad(o == 0, 1); nb = e[:-2, 1:-1] | e[2:, 1:-1] | e[1:-1, :-2] | e[1:-1, 2:]; o[(o != 0) & nb] = K; return o          # contorno preto
IDX = {0: {K: 1, R: 2, H: 3, G: 1, C: 3, L: 2, V: 1}, 1: {K: 1, R: 1, H: 2, G: 2, C: 3, L: 3, V: 3}, 2: {K: 1, R: 2, H: 2, G: 1, C: 2, L: 3, V: 1}, 3: {K: 1, R: 2, H: 2, G: 1, C: 3, L: 2, V: 3}}
BAD = {0: {G: 1, C: 3, L: 2, V: 3}, 1: {R: 4, H: 3, L: 6, V: 2}, 2: {H: .7, G: 1, C: 4, L: 0, V: 4}, 3: {H: .7, G: 1, C: 3, L: 3}}
BGI = np.array([[0, 0, 1, 1, 2, 3, 1, 3], [0, 0, 2, 2, 2, 1, 2, 3]])     # cor do modelo -> indice na paleta 0 do fundo; e na 3, para os tiles com vidro
CTF = [256]                                              # primeiro tile de fundo que usa a paleta 3
def mix(k):
    """por celula: usa a paleta 3 (mais vidro que lataria)?; pixels que nenhuma paleta cobre e viram sprite"""
    H_, W_ = k.shape; c = k.reshape(H_//8, 8, W_//8, 8); v, b = (c == V).sum((1, 3)), np.isin(c, (R, H, L)).sum((1, 3)); g = (v > 0) & (v >= b); u = g.repeat(8, 0).repeat(8, 1); return g, np.where(u, np.isin(k, (R, H)), (k == V))
ROW0 = 18                                                # linha de tiles em que comecam os deslocamentos dos tiles de fundo do carro
def layout(o, dy):
    """miolo em tiles de fundo (8x8 inteiramente cobertos), resto e lanternas em sprites 8x16 com x livre.  o: [112, 112], origem na tela (72, 112)"""
    best = None; H_, W_ = o.shape
    for dx in range(-3, 4):
        k = np.roll(o, (dy, dx), (0, 1)); full = (k.reshape(H_//8, 8, W_//8, 8) != 0).all((1, 3)); need = (k != 0) & ~full.repeat(8, 0).repeat(8, 1) | (k == L) | (mix(k)[1] & full.repeat(8, 0).repeat(8, 1)); ys = np.nonzero(need.any(1))[0]
        for oy in range(ys.min()-15, ys.min()+1):
            sp = []; cost = 0
            for y in range(oy, ys.max()+1, 16):
                m = need[max(0, y):y+16].any(0); x = 0; n = 0
                while m[x:].any():
                    x += int(np.argmax(m[x:])); e = x+8
                    sp.append((x, y)); n += 1; x = e
                cost += n*(3 if 112+y < 146 else 1.5 if 112+y < 158 else 1)
            if best is None or cost < best[0]: best = (cost, dx, k, full, sp)
    return best
def build():
    """tiles de sprite [128, 8, 8]; por pose (3 + 3 espelhadas): sprites (x, y, tile, atributo), tiles de fundo (deslocamento a partir da linha ROW0, indice), caixas que escondem o que esta' atras; tiles de fundo"""
    P = []; T = []; seen = {}; BT = []; bs = {}
    R_ = [np.pad(raster(y), ((8, 8), (8, 8))) for y in YAW]
    dy = min(range(-3, 4), key=lambda d: sum(layout(o, d)[0] for o in R_))
    for yaw, o in zip(YAW, R_):
        cost, dx, k, full, sp = layout(o, dy); l = []; er = 0
        for x, y in sp:
            g = np.zeros((16, 8), int); u = k[max(0, y):y+16, x:x+8]; g[max(0, -y):max(0, -y)+u.shape[0], :u.shape[1]] = u; e = [sum(b.get(c, 0)*(g == c).sum() for c in range(1, 8)) for b in list(BAD.values())[1:]]; i = int(np.argmin(e)); p = i+1; er += e[i]
            t = np.vectorize(lambda v: IDX[p].get(v, 0))(g).astype(np.uint8); kk = t.tobytes()
            if kk not in seen: seen[kk] = len(T)//2; T.extend([t[:8], t[8:]])
            l.append((x+72, y+112, seen[kk]*2, p))
        n = np.zeros(300, int)
        for x, y, _, _ in l: n[y:y+16] += 1
        kv = k != 0; w = kv.sum(1); top = int(np.nonzero(w)[0][0]); bot = int(np.nonzero(w)[0][-1]); wide = int(np.nonzero(w > .86*w.max())[0][0]); mid = (top+wide)//2
        def rng(r): c = np.nonzero(kv[r])[0]; return int(c[0])+72, int(c[-1])+73
        a, b = rng(mid); c, d = rng((wide+bot)//2); box = [(a+3, b-10, 112+top-13, 112+wide-10), (c+3, d-10, 112+wide-10, 112+bot)]
        P.append(dict(sp=l, k=k, full=full, box=box)); print('pose', yaw, 'desvio', dx, dy, 'sprites', len(l), 'por linha', n[120:180:4].tolist(), 'tiles', int(full.sum()), 'erro', round(er, 1), 'caixas', box)
    for m in (0, 1):
        for q in P[:3]:
            k = q['k'][:, ::-1] if m else q['k']; full = q['full'][:, ::-1] if m else q['full']; bg = []; gl = mix(k)[0]
            for r, c in np.argwhere(full):
                t = BGI[int(gl[r, c]), k[r*8:r*8+8, c*8:c*8+8]].astype(np.uint8); kk = (bool(gl[r, c]), t.tobytes())
                if kk not in bs: bs[kk] = len(BT); BT.append(t)
                r1 = int(r)+14-ROW0; assert 0 <= r1 < 8, r; bg.append((r1*32+int(c)+9, bs[kk]))
            q2 = dict(sp=[(256-x-8 if m else x, y, t, p | m*64) for x, y, t, p in q['sp']], bg=bg, box=[(256-8-x1+1, 256-8-x0+1, y0, y1) if m else (x0, x1, y0, y1) for x0, x1, y0, y1 in q['box']]); P.append(q2)
    o = sorted(bs, key=lambda q: q[0]); new = {bs[q]: n for n, q in enumerate(o)}; BT = [BT[bs[q]] for q in o]; CTF[0] = sum(not q[0] for q in o)
    for q in P[3:]: q['bg'] = [(a, new[b]) for a, b in q['bg']]
    assert len(T) <= 128, len(T); k = np.zeros((128, 8, 8), np.uint8); k[:len(T)] = T; print('carro dirigido:', len(T)//2, 'sprites,', len(BT), 'tiles de fundo'); return k, P[3:], np.array(BT)
def apply(g, tl, pose):
    """poe os tiles de fundo do carro na imagem [240, 256] (cores NES)"""
    PL = np.array(BGPALS); g = g.copy()
    for off, i in pose['bg']: r, c = ROW0+off//32, off % 32; g[r*8:r*8+8, c*8:c*8+8] = PL[tl[i]+(12 if i >= CTF[0] else 0)]
    return g
if __name__ == '__main__':
    import sys, simrua, genrua as gen; from PIL import Image; o = gen.build('build/rua/vq.npz'); k, F_, bt = build(); ims = []
    for i, a, br in ((0, 192, 0), (1, 186, 0), (2, 176, 1), (5, 200, 0)):
        im = apply(gen.render(o, int(16.5*256), int(23*256), a), bt, F_[i]); sp = list(SPAL); sp[11] = BRAKE if br else sp[11]; only = np.full((240, 256), 0x30)
        for x, y, t, p in F_[i]['sp'][::-1]:
            g = np.vstack(k[t:t+2]); g = g[:, ::-1] if p & 64 else g
            for r in range(16):
                for c in range(8):
                    if g[r, c]: im[y+r, x+c] = only[y+r, x+c] = sp[(p & 3)*4+g[r, c]]
        ims.append(simrua.RGB[np.hstack([im[104:192, 64:192], only[104:192, 64:192]])])
    Image.fromarray(np.vstack([np.hstack(ims[:2]), np.hstack(ims[2:])])).resize((1536, 528), 0).save(sys.argv[1])
