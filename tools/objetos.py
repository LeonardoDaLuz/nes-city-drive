"""Carro estacionado e personagem a pe': modelos 3D simples (arte original) desenhados em 9 angulos (+ espelho = 16) e varios
tamanhos, convertidos em sprites 8x16.  Cada vista: lista (x, y, paleta); os tiles sao sequenciais dentro do banco."""
import math, os, pickle, sys
from multiprocessing import Pool
import numpy as np
import carro
F, EYE = carro.F, carro.EYE
K, R, H, G, C, L, V, B, S, J = 1, 2, 3, 4, 5, 6, 7, 8, 9, 10       # ... S pele, J camisa branca; terno = K com brilho G
FOOTPAL = [0x0f, 0x00, 0x37]                            # paleta 2 a pe' (dirigindo ela e' a da lanterna)
ZCAR = [1.6, 1.78, carro.DIST, 2.3, 2.7, 3.2, 3.9, 4.8, 6.0, 7.6, 10, 14]
ZMAN = [.95, 1.04, 1.14, 1.26, 1.47, 1.7, carro.DIST, 2.4, 2.95, 3.7]
NPH, MYAW = 6, 5                                        # fases da passada (+ parado); 5 angulos + espelho = 8 direcoes
def car_quads():
    q = carro.quads(); l = carro.LEN/2
    def front(x0, x1, y0, y1, c, e=.02): z = lambda y: l-.05*(y-.2)/.58+e; q.append(([(x0, y0, z(y0)), (x1, y0, z(y0)), (x1, y1, z(y1)), (x0, y1, z(y1))], c))
    box = [(-.82, .82)]
    front(-.82, .82, .2, .36, C, .06); front(-.79, .79, .37, .40, K)
    for s in (-1, 1): a, b = sorted((s*.76, s*.46)); front(a, b, .47, .70, K); front(a+.03, b-.03, .50, .67, C, .03)
    front(-.40, .40, .48, .68, K)
    zc = lambda y: l-.95-.3*(y-.78)/.6+.02; wx = lambda y: .74-.13*(y-.78)/.6
    q.append(([(s*(wx(y)-.06), y, zc(y)) for s, y in ((-1, .85), (1, .85), (1, 1.30), (-1, 1.30))], K)); q.append(([(s*(wx(y)-.1), y, zc(y)+.02) for s, y in ((-1, .89), (1, .89), (1, 1.26), (-1, 1.26))], V)); return q
def man_quads(ph):
    """ph: -1 parado; 0..NPH-1 fase da corrida leve"""
    q = []; sun = np.array([-.55, .6, -.58])
    def face(pts, c):
        if c == K and suit:                              # terno preto: brilho cinza onde bate a luz
            n = np.cross(np.subtract(pts[1], pts[0]), np.subtract(pts[2], pts[0])); m = np.linalg.norm(n); mid = np.mean(pts, 0)
            if m > 0 and abs(n @ sun)/m > .84 and ((mid-ctr) @ sun) > 0: c = G
        q.append((pts, c))
    def tube(p0, p1, r0, r1, c, sq=1.0, n=12):
        nonlocal ctr
        p0, p1 = np.array(p0, float), np.array(p1, float); ctr = (p0+p1)/2; d = (p1-p0)/np.linalg.norm(p1-p0); v = np.cross(d, [1.0, 0, 0]); v /= np.linalg.norm(v); u = np.cross(v, d)
        ring = lambda p, r: [tuple(p+r*(u*math.cos(t)+v*math.sin(t)*sq)) for t in np.arange(n)*2*math.pi/n]; a, b = ring(p0, r0), ring(p1, r1)
        for i in range(n): face([a[i], a[(i+1) % n], b[(i+1) % n], b[i]], c)
        for r in (a, b): q.extend([([r[0], r[i], r[i+1], r[i+1]], c) for i in range(1, n-1)])
    def ball(c, rx, ry, rz, col):
        nonlocal ctr
        ctr = np.array(c); P = lambda t, a: (c[0]+rx*math.cos(t)*math.sin(a), c[1]+ry*math.sin(t), c[2]+rz*math.cos(t)*math.cos(a))
        for i in range(8):
            t0, t1 = [-math.pi/2+(i+k)*math.pi/8 for k in (0, 1)]
            for j in range(16): a0, a1 = j*math.pi/8, (j+1)*math.pi/8; face([P(t0, a0), P(t0, a1), P(t1, a1), P(t1, a0)], col((t0+t1)/2, (a0+a1)/2) if callable(col) else col)
    suit = True; ctr = np.zeros(3); run_ = ph >= 0; lean = .13 if run_ else 0; legs = []
    for s in (-1, 1):
        f = 2*math.pi*(ph+.5)/NPH+(math.pi if s > 0 else 0); th = .62*math.sin(f) if run_ else 0; kn = .22+1.25*max(0, math.cos(f)) if run_ else .02
        k = np.array([s*.095, -.43*math.cos(th), .43*math.sin(th)]); sh = th-kn; a = k+np.array([0, -.40*math.cos(sh), .40*math.sin(sh)]); fp = sh*.55; toe = a+np.array([0, -.03+.17*math.sin(fp), .17*math.cos(fp)]); heel = a+np.array([0, -.03-.05*math.sin(fp), -.07*math.cos(fp)]); legs.append((s, k, a, toe, heel))
    hy = -min(min(t[1], h[1])-.045 for _, _, _, t, h in legs); hip = np.array([0, hy, 0])
    for s, k, a, toe, heel in legs:
        tube(hip+[s*.09, 0, 0], hip+k, .10, .080, K); ball(hip+k, .080, .080, .080, K); tube(hip+k, hip+a, .078, .068, K); tube(hip+heel, hip+toe, .058, .048, K)
    up = lambda h, z=0: np.array([0, hy+h*math.cos(lean), z+h*math.sin(lean)])
    tube(up(-.10), up(.14), .185, .165, K, .70); tube(up(.13), up(.42), .163, .21, K, .64); tube(up(.42), up(.525), .21, .09, K, .62); suit = False; tube(up(.505), up(.55), .078, .07, J); tube(up(.54), up(.62), .062, .06, S)
    fr = lambda x, h, z: tuple(up(h, z)+[x, 0, 0])       # camisa e gravata no peito; colarinho atras
    q.append(([fr(-.11, .50, .085), fr(.11, .50, .085), fr(.02, .17, .152), fr(-.02, .17, .152)], J)); q.append(([fr(-.024, .49, .11), fr(.024, .49, .11), fr(.022, .20, .162), fr(-.022, .20, .162)], K)); suit = True
    for s in (-1, 1):
        f = 2*math.pi*(ph+.5)/NPH+(0 if s > 0 else math.pi); al = .75*math.sin(f)-.12 if run_ else -.04; el = 1.45 if run_ else .16; sho = up(.44)+[s*.215, 0, 0]
        e = sho+np.array([s*.035, -.25*math.cos(al), .25*math.sin(al)]); fa = al+el; h = e+np.array([-s*(.05 if run_ else 0), -.23*math.cos(fa), .23*math.sin(fa)]); ball(sho, .078, .078, .078, K); tube(sho, e, .070, .060, K); w = e+(h-e)*.80; tube(e, w, .060, .052, K); suit = False; tube(w, e+(h-e)*.93, .056, .054, J); ball(h, .052, .058, .052, S); suit = True
    suit = False; c = up(.74, .02); cab = lambda t, a: K if (t > .5 or (math.cos(a) < -.35 and t > -1.0) or (math.cos(a) < .2 and t > -.1) or (math.cos(a) < .6 and t > .2)) else S; ball(c, .135, .165, .145, cab)
    for s in (-1, 1): q.append(([tuple(c+np.array(v)) for v in ((s*.03, -.015, .15), (s*.075, -.015, .14), (s*.075, .03, .14), (s*.03, .03, .15))], K))
    return q
def raster(quads, yaw, z, ss, edge):
    """indices de cor [altura, 224]; coluna 112 = centro, linha 40 = horizonte"""
    zm = z*3.5; W, HH = 224, (40+int(F*EYE/max(zm-1.6, 2.4))+14 if zm > 4.9 else 40+int(F*EYE/(zm-.55))+4); img = np.zeros((HH*ss, W*ss), np.int8); zb = np.full(img.shape, 1e9); a = math.radians(yaw); ca, sa = math.cos(a), math.sin(a)
    for pts, c in quads:
        P = np.array([(x*ca+w*sa, y, -x*sa+w*ca+zm) for x, y, w in pts]); s = np.stack([(F*P[:, 0]/P[:, 2]+112)*ss, (F*(EYE-P[:, 1])/P[:, 2]+40)*ss], 1); iz = 1/P[:, 2]
        for t in ((0, 1, 2), (0, 2, 3)):
            (x0, y0), (x1, y1), (x2, y2) = s[list(t)]; d = (x1-x0)*(y2-y0)-(x2-x0)*(y1-y0)
            if abs(d) < 1e-9: continue
            l, r, u, v = max(0, int(min(x0, x1, x2))), min(W*ss, int(max(x0, x1, x2))+2), max(0, int(min(y0, y1, y2))), min(HH*ss, int(max(y0, y1, y2))+2)
            if l >= r or u >= v: continue
            Y, X = np.mgrid[u:v, l:r]+.5; b = ((X-x0)*(y2-y0)-(x2-x0)*(Y-y0))/d; g = ((x1-x0)*(Y-y0)-(X-x0)*(y1-y0))/d; m = (b >= 0) & (g >= 0) & (b+g <= 1); zz = 1/np.where(m, (1-b-g)*iz[t[0]]+b*iz[t[1]]+g*iz[t[2]], 1); n = m & (zz < zb[u:v, l:r]-1e-6)
            zb[u:v, l:r][n] = zz[n]; img[u:v, l:r][n] = c
    f = lambda A: A.reshape(HH, ss, W, ss).transpose(0, 2, 1, 3).reshape(HH, W, -1); I, Z = f(img), f(zb); o = np.stack([(I == c).sum(2) for c in range(11)], 2).argmax(2); Zm = Z.min(2)
    p = np.pad(o == 0, 1, constant_values=True); nb = p[:-2, 1:-1] | p[2:, 1:-1] | p[1:-1, :-2] | p[1:-1, 2:]; thin = z > 5
    if not thin: o[(o != 0) & nb] = K
    if edge and z < 3:                                   # contorno entre partes (braco/tronco, pernas)
        for ax in (0, 1):
            r = np.roll(o, 1, ax); d = np.roll(Zm, 1, ax)-Zm; m = (o != 0) & (r != 0) & (d < -edge) & (d > -3); o[m & (o == K) & (r == K)] = G; o[m & (o != K) & (o != G)] = K
    return o
KINDS = {  # paletas permitidas: cor do modelo -> indice; custo quando nao existe
 'car': {3: ({K: 1, R: 2, H: 2, G: 1, C: 3, L: 2, V: 3}, {H: .5, G: 1, C: 2.5, L: .7}), 1: ({K: 1, R: 1, H: 2, G: 2, C: 3, L: 2, V: 3}, {R: 4, H: 3, L: 4, V: 2})},
 'man': {1: ({K: 1, G: 2, J: 3, S: 3}, {S: 1.6}), 2: ({K: 1, G: 2, J: 3, S: 3}, {J: 1.3})}}
VAR = {3: ({K: 1, R: 2, H: 2, G: 1, C: 3, L: 2, V: 3}, {K: 1, R: 3, H: 3, G: 2, C: 2, L: 1, V: 2}), 1: ({K: 1, R: 1, H: 2, G: 2, C: 3, L: 2, V: 3}, {K: 1, R: 3, H: 3, G: 2, C: 2, L: 1, V: 2})}     # taxi, prata
def split(o, kind, lam=5):
    """-> registros (coluna | codigo << 4) numa grade com origem (ox, oy); codigo = linha*n. de paletas + paleta"""
    ys, xs = np.nonzero(o); pal = KINDS[kind]; PK = list(pal); er = np.zeros((len(PK), 11))
    for i, p in enumerate(PK):
        for c, v in pal[p][1].items(): er[i, c] = v
    pad = 24; op = np.pad(o, pad); I = np.pad(er[:, op], ((0, 0), (1, 0), (1, 0))).cumsum(1).cumsum(2); N = np.pad(op != 0, ((1, 0), (1, 0))).cumsum(0).cumsum(1); best = None
    y0, y1, x0, x1 = ys.min()+pad, ys.max()+pad, xs.min()+pad, xs.max()+pad
    for ox in range(x0-7, x0+1):
        for oy in range(y0-15, y0+1):
            nr, nc = (y1-oy)//16+1, (x1-ox)//8+1
            if nr*len(PK) > 16 or nc > 16: continue
            gr, gc = np.mgrid[:nr, :nc]; r, c = oy+16*gr, ox+8*gc; r2, c2 = np.minimum(r+16, I.shape[1]-1), np.minimum(c+8, I.shape[2]-1); s = lambda A: A[..., r2, c2]-A[..., r, c2]-A[..., r2, c]+A[..., r, c]; full = s(N) > 0; e = s(I)
            k = (e.min(0)*full).sum()+lam*full.sum()+3*nc
            if best is None or k < best[0]: best = (k, gr[full], gc[full], e.argmin(0)[full], nc, ox, oy)
    _, gr, gc, p, nc, ox, oy = best; rec, T = [], []
    for r, c, i in zip(gr, gc, p):
        g = op[oy+16*r:oy+16*r+16, ox+8*c:ox+8*c+8]; g = np.pad(g, ((0, 16-g.shape[0]), (0, 8-g.shape[1]))); lut = np.zeros(11, np.uint8)
        for a, v in pal[PK[i]][0].items(): lut[a] = v
        rec.append(int(c) | (int(r)*len(PK)+int(i)) << 4); t = [lut[g]]
        if kind == 'car':
            for m in VAR[PK[i]]:
                l2 = np.zeros(11, np.uint8)
                for a, v in m.items(): l2[a] = v
                t.append(l2[g])
        T.append(t)
    return rec, T, int(nc), int(ox)-pad-112, int(oy)-pad-40+119
def _one(a):
    kind, z, yaw, step = a; o = raster(car_quads() if kind == 'car' else man_quads(step), yaw, z, 4, .13 if kind == 'man' else 0); return split(o, kind)
def build(cache):
    if os.path.exists(cache): return pickle.load(open(cache, 'rb'))
    jobs = [('car', z, y*22.5, 0) for z in ZCAR for y in range(9)]+[('man', z, y*45., s) for z in ZMAN for s in range(-1, NPH) for y in range(MYAW)]
    with Pool(max(1, (os.cpu_count() or 4)*3//4)) as p: V_ = p.map(_one, jobs, 4)
    out = {}; n = len(ZCAR)*9
    for kind, vs in (('car', V_[:n]), ('man', V_[n:])):  # empacota em paginas de 1 KB (32 sprites); uma vista so' ocupa 2 se passar de 32
        nv = 3 if kind == 'car' else 1; tiles = [[] for _ in range(nv)]; l = []; zero = np.zeros((16, 8), np.uint8)
        def pad():
            while len(tiles[0]) % 32: [t.append(zero) for t in tiles]
        for rec, T, nc, ox, oy in vs:
            assert len(rec) <= 64, len(rec)
            if len(tiles[0]) % 32+len(T) > 32: pad()
            l.append(dict(rec=rec, pg=len(tiles[0])//32, t=len(tiles[0]) % 32, nc=nc, ox=ox, oy=oy, kind=kind)); [tiles[k].append(t[k]) for t in T for k in range(nv)]
        pad(); out[kind] = l; out[kind+'chr'] = np.array(tiles).reshape(nv, -1, 64, 8, 8); print(kind, len(l), 'vistas; sprites', sum(len(v['rec']) for v in l), 'maximo', max(len(v['rec']) for v in l), 'colunas', max(v['nc'] for v in l), 'paginas', out[kind+'chr'].shape[:2])
    pickle.dump(out, open(cache, 'wb')); return out
def paint(im, o, v, cx, mirror, sp, var=0):
    PK = [[3, 1], [0, 1], [1, 1]][var] if v['kind'] == 'car' else list(KINDS[v['kind']])
    for i, q in enumerate(v['rec']):
        x, y, p = v['ox']+8*(q & 15), v['oy']+(q >> 4)//len(PK)*16, PK[(q >> 4) % len(PK)]
        g = o[v['kind']+'chr'][var].reshape(-1, 16, 8)[v['pg']*32+v['t']+i]; g = g[:, ::-1] if mirror else g; X = cx+(-x-8 if mirror else x)
        for r in range(16):
            for c in range(8):
                if g[r, c] and 0 <= X+c < 256 and 0 <= y+1+r < 240: im[y+1+r, X+c] = sp[p*4+g[r, c]]
if __name__ == '__main__':
    import simrua, genrua as gen; from PIL import Image
    o = build(sys.argv[2]); sp = list(carro.SPAL); sp[9:12] = FOOTPAL; w = gen.build('build/rua/vq.npz'); ims = []
    im = np.full((240, 256*3), 0x2d); im[110:] = 0x10
    for k in range(9): c = im[:, k*85:]; t = np.full((240, 256), -1); paint(t, o, o['car'][2*9+k], 42, False, sp); t = t[:, :min(85, c.shape[1])]; c[:, :t.shape[1]][t >= 0] = t[t >= 0]
    for var in (1, 2):
        for k in range(9): c = im[var*50+10:, k*85:]; t = np.full((240, 256), -1); paint(t, o, o['car'][4*9+k], 42, False, sp, var); t = t[:len(c), :min(85, c.shape[1])]; c = c[:, :t.shape[1]]; c[t >= 0] = t[t >= 0]
    Image.fromarray(simrua.RGB[im[90:]]).resize((1536, 300), 0).save(sys.argv[1])
