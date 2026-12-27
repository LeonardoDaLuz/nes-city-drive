"""Render de referencia no PC: um raio por pixel, sem nenhum arredondamento de tabela.  Serve de alvo para os tiles e de regua para medir a ROM.
cena(px, py, a) -> tom [240, 256] (0 ceu, 1 preto, 2 cor, 3 escuro, 4 claro), paleta da cor, altura h da parede por coluna (0 = ceu)"""
import math
import numpy as np
import genrua as G
def raios(px, py, a):
    """por coluna de pixel: distancia, face (0 leste/oeste, 1 norte/sul), celula, u na parede, compressao"""
    x = np.arange(256)-127.5; an = a*math.pi/128; rx, ry = math.cos(an)-x/G.F*math.sin(an), math.sin(an)+x/G.F*math.cos(an); X, Y = px/256, py/256
    cx, cy = np.full(256, int(X)), np.full(256, int(Y)); sx, sy = np.where(rx > 0, 1, -1), np.where(ry > 0, 1, -1); ax, ay = 1/np.maximum(abs(rx), 1e-9), 1/np.maximum(abs(ry), 1e-9)
    tx, ty = np.where(sx > 0, cx+1-X, X-cx)*ax, np.where(sy > 0, cy+1-Y, Y-cy)*ay; z = np.zeros(256); e = np.zeros(256, int); v = np.zeros(256, int); on = np.ones(256, bool)
    while on.any():
        m = on & (tx < ty); n = on & ~m; cx[m] += sx[m]; z[m] = tx[m]; e[m] = 0; tx[m] += ax[m]; cy[n] += sy[n]; z[n] = ty[n]; e[n] = 1; ty[n] += ay[n]; v[on] = G.GRID[cy[on], cx[on]]; on = v < 128
    u = np.where(e == 0, Y+z*ry, X+z*rx) % 1; u = np.where(np.where(e == 0, rx < 0, ry > 0), 1-u, u); return z, e, v, u, z/G.F/np.where(e == 0, abs(rx), abs(ry)), x, an
_r = np.arange(120)+.5
def eixo(cam, i):
    """zonas exatas de um eixo do chao [120, 256]; i = angulo da camera em relacao a ele"""
    r = _r[:, None]; x = np.arange(256)-127.5; c, s = math.cos(i*math.pi/128), math.sin(i*math.pi/128); return G.zones((cam/256+G.EYE/r*(G.F*c-x*s)) % 10+10, np.maximum(np.hypot(G.EYE/r*s, G.EYE/r**2*(G.F*c-x*s)), 1e-6))
def cena(px, py, a, com_chao=False):
    z, e, v, u, dd, x, an = raios(px, py, a); chao = G.fcompose(eixo(px, a), eixo(py, (a-64) & 255))
    t = np.zeros((240, 256), int); t[120:] = chao; pal = np.full((240, 256), G.YEL); ok = v != G.MISS; i = np.nonzero(ok)[0]; h = np.where(ok, G.HZ/z, 0)
    if len(i):
        L = np.log(np.maximum(h[i], G.HMN)/G.HMN)/G.LSTEP; U = G.umaskp(dd[i], u[i]); n = len(i); LL, tt = np.repeat(L, 15), np.tile(np.arange(15), n); o = np.zeros(n*15)
        V = G.vlow(LL, o, tt, True)[:, :, :1]; k = G.wcompose(V, U.repeat(15, 0), False).reshape(n, 120).T; m = (V != 7).reshape(n, 120).T; b = t[120:, i]; b[m] = k[m]; t[120:, i] = b
        V = G.vup(LL, o, tt, np.repeat(v[i] >> 2 & 1, 15), True)[:, ::-1, :1]; t[:120, i] = G.wcompose(V, U.repeat(15, 0), True).reshape(n, 120).T[::-1]
        p = np.where(e == 0, v >> 3 & 3, v & 3)[i]; pal[:120, i] = p; b = pal[120:, i]; b[m] = np.broadcast_to(p, m.shape)[m]; pal[120:, i] = b
    return (t, pal, h, chao) if com_chao else (t, pal, h)
def cores(t, pal): C = np.array(G.PAL); return np.where(t == 0, C[15], np.where(t == 1, C[0], np.where(t == 3, C[2], np.where(t == 4, C[3], C[pal*4+1]))))
# ------------------------------------------------------------------ regua ------
def medir(im, px, py, a, ref=None):
    """im: imagem [240, 256] em cores NES.  Desvio medio, em pixels, de cada linha em relacao 'a reta verdadeira"""
    t, pal, h = ref or cena(px, py, a); E = cores(t, pal); C = np.array(G.PAL); D = {}; wall = np.zeros((240, 256), bool); wall[:120] = True; yb = 120+h; Y = np.arange(240)[:, None]; wall |= Y+.5 < yb+2; far = np.zeros((240, 256), bool); far[:128] = True
    fl = ~wall & ~far; r = lambda n, d, l: D.__setitem__(n, np.array([float(d), float(l)]))
    A, B = (E == C[3]) & fl, (im == C[3]) & fl; r('calcada', (A != B).sum(), _comp2(E == C[3], fl))
    A, B = (E == C[5]) & fl, (im == C[5]) & fl; r('faixa', (A != B).sum(), _comp2(E == C[5], fl))
    e, s = [], []                                        # base dos predios: ultima linha que nao e' calcada, perto da base verdadeira
    for x in np.nonzero((h > 10) & (h < 112))[0]:
        y = int(round(yb[x])); w = im[max(120, y-7):min(240, y+8), x] != C[3]; w0 = E[max(120, y-7):min(240, y+8), x] != C[3]
        if (E[y+1:min(240, y+8), x] != C[3]).any() or not w0.any() or not w.any(): continue
        e.append(np.nonzero(w)[0][-1]-np.nonzero(w0)[0][-1])
    e = np.array(e, float); r('base', abs(e).sum(), len(e)); u = slice(0, 120); r('fachada %', 100*(E[u] != im[u]).sum(), 120*256); r('tela %', 100*(E != im).sum(), 240*256); return D
def _comp2(m, fl):
    """comprimento (px) das fronteiras de uma mascara dentro de fl"""
    H, V = (m[:, 1:] != m[:, :-1]) & fl[:, 1:] & fl[:, :-1], (m[1:] != m[:-1]) & fl[1:] & fl[:-1]; p = lambda d: np.pad(d, ((0, 240-d.shape[0]), (0, 256-d.shape[1]))).reshape(30, 8, 32, 8).sum((1, 3)); return np.hypot(p(H), p(V)).sum()
def resumo(l): return '  '.join(f'{k} {sum(d[k][0] for d in l)/max(1, sum(d[k][1] for d in l)):.2f}' for k in l[0])
