#!/usr/bin/env python3
"""Gera as figuras do README a partir das tabelas e dos tiles que vao na ROM (build/rua).  uso: figuras.py  -> docs/img/*.png"""
import math, os, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont
import carro, objetos, genrua as G
from simrua import RGB
OUT = 'docs/img'; os.makedirs(OUT, exist_ok=True); o = G.build('build/rua/vq.npz'); G.book(o); OB = objetos.build('build/rua/obj.pkl')
BG, FG, DIM = (24, 26, 32), (235, 235, 235), (150, 155, 165)
FONTES = {}
def font(n, bold=False):
    """fonte do sistema que tenha acentos e setas (fontconfig)"""
    if bold not in FONTES: FONTES[bold] = subprocess.run(['fc-match', '-f', '%{file}', 'sans:lang=pt:charset=e3 2192 d7 2022'+(':bold' if bold else '')], capture_output=True, text=True).stdout
    return ImageFont.truetype(FONTES[bold], n)
def up(a, k): return np.asarray(a).repeat(k, 0).repeat(k, 1)
class Tela:
    def __init__(s, w, h): s.im = Image.new('RGB', (w, h), BG); s.d = ImageDraw.Draw(s.im)
    def img(s, a, x, y): s.im.paste(Image.fromarray(np.asarray(a, np.uint8)), (x, y))
    def txt(s, x, y, t, n=16, c=FG, b=False, a='la'): s.d.text((x, y), t, fill=c, font=font(n, b), anchor=a)
    def salva(s, n): s.im.quantize(256, dither=0).save(f'{OUT}/{n}.png', optimize=True); print(n, s.im.size, os.path.getsize(f'{OUT}/{n}.png')//1024, 'KB')
def cor(P, pal=0):
    """tile em tons (0-4) -> RGB, como o NES mostraria"""
    P = np.asarray(P); sky = (P == 0).any(); g = G.encode(P[None], np.array([sky]))[0]; return RGB[np.array(G.PAL)[(3 if sky else pal)*4+g]]
POSE = (int(15.4*256), int(21.0*256), 200)
quadro = lambda p: RGB[G.render(o, *p)]

# ---------------------------------------------------------------- 1. raios
def raios():
    px, py, a = POSE; k = 26; x0, y0, n = 9, 8, 15; t = Tela(n*k+30+768, 720+44)
    for j in range(n):
        for i in range(n):
            v = G.GRID[y0+j, x0+i]; c = RGB[G.PAL[(v & 3)*4+1]] if v >= 128 else (70, 72, 78); t.d.rectangle((10+i*k, 44+j*k, 9+(i+1)*k, 43+(j+1)*k), fill=tuple(int(z) for z in c), outline=BG)
    P = lambda x, y: (10+(x-x0)*k, 44+(y-y0)*k); cs = G.columns(px, py, a); c0 = (px/256, py/256)
    for tx in range(32):
        dx, dy = G.RX[tx, a], G.RX[tx, (a-64) & 255]; c = cs[tx]; z = G.HZ/G.hL(c['L']) if c else 14
        t.d.line([P(*c0), P(c0[0]+z*dx, c0[1]+z*dy)], fill=(255, 220, 60) if tx % 2 else (255, 150, 40), width=1)
    X, Y = P(*c0); t.d.ellipse((X-5, Y-5, X+5, Y+5), fill=(255, 255, 255)); im = up(quadro(POSE), 3).copy(); im[:, ::24] = im[:, ::24]//2+np.array([128, 75, 20])//1
    for i in (0, 1): t.d.rectangle((10, 0, 11, 1), fill=BG)
    mask = Image.new('RGB', (n*k+20, 764), BG); m = t.im.crop((10, 44, 10+n*k, 44+n*k)); t.im.paste(mask, (0, 0)); t.im.paste(m, (10, 44))
    t.img(im, n*k+30, 44); t.txt(10, 12, 'Mapa: 1 raio por coluna de tiles (32)', 17, b=True); t.txt(n*k+30, 12, 'Tela: cada raio decide uma coluna de 8 pixels', 17, b=True)
    y = 44+n*k+16
    for l in ('Cada raio devolve só 4 coisas:', '  • distância → altura da parede (128 passos)', '  • ângulo da parede → inclinação (24 passos)', '  • compressão horizontal (32 passos)', '  • posição na textura (256 passos)', '', 'Com isso a CPU escolhe tiles prontos.', 'Nenhum pixel é desenhado durante o jogo.'): t.txt(12, y, l, 15, DIM if l.startswith(' ') else FG); y += 26
    t.salva('01-raios')

# ---------------------------------------------------------------- 2. a mesma fachada em varias distancias e angulos
def cu(L, s, u, var=1):
    """codigo da compressao horizontal para uma parede de altura hL(L) e inclinacao s, no meio da tela"""
    z = G.HZ/G.hL(L); th = G.SMAG[s % 12]/120*G.F; dd = z/G.F*math.sqrt(1+th*th); return int(np.clip(round(math.log(dd/G.DMIN)/math.log(G.DMAX/G.DMIN)*(G.ND-1)), 0, G.ND-1)), dd
def tile(Lc, s, t, d, u, var):
    v = o['vu'][var, s, Lc]
    return np.zeros((8, 8), int) if t >= v[15] else o['wu'][o['pu'][o['sets'][s], v[t], o['ucode'][d, int(u) & 255]]]
def pedaco(h, s, cols, rows, u0, var=1):
    """pedaco de fachada acima do olho, montado com os tiles da ROM"""
    im = np.zeros((rows*8, cols*8, 3), np.uint8); T = G.SMAG[s % 12]/120*(-1 if s >= 12 else 1); m = cols//2
    for c in range(cols):
        x = (c-m)*8; hh = h*(1+T*x)
        if hh < G.HMN: im[:, c*8:c*8+8] = RGB[carro.CEU]; continue
        L = min(255, math.log(hh/G.HMN)/G.LSTEP); d, dd = cu(L, s, 0); z0 = G.HZ/h; th = T*G.F
        u = u0+256*(z0/G.F*x*math.sqrt(1+th*th)/(1+T*x))                     # posicao na parede, com perspectiva
        for t in range(rows): im[(rows-1-t)*8:(rows-t)*8, c*8:c*8+8] = cor(tile(int(L)>>1, s, t, d, u, var))
    return im
def fachadas():
    hs = [12, 18, 27, 40, 60, 90]; ss = [0, 5, 8, 10]; k = 2; C, R = 9, 15; w, h = C*8*k, R*8*k; t = Tela(150+len(hs)*(w+10), 84+len(ss)*(h+10))
    t.txt(150, 10, 'A mesma fachada, montada só com tiles prontos da ROM', 18, b=True)
    for i, H in enumerate(hs): t.txt(150+i*(w+10)+w//2, 60, f'{G.HZ/H*3.5:.0f} m', 16, a='mm')
    for j, s in enumerate(ss):
        ang = math.degrees(math.atan(G.SMAG[s]/120*G.F)); t.txt(12, 84+j*(h+10)+h//2-12, 'de frente' if not s else f'{ang:.0f}° de lado', 16); t.txt(12, 84+j*(h+10)+h//2+10, f'inclinação {s}', 13, DIM)
        for i, H in enumerate(hs): t.img(up(pedaco(H, s, C, R, 64), k), 150+i*(w+10), 84+j*(h+10))
    t.salva('02-fachadas')
def umtile():
    """o tile que cobre o mesmo ponto da parede (meio da janela do 1o andar)"""
    hs = np.geomspace(6, 92, 10); ss = [22, 20, 17, 14, 0, 2, 5, 8, 10]; k = 9; g = 8*k; t = Tela(150+len(hs)*(g+8), 78+len(ss)*(g+8)); w = G.W0+(G.WA+.2*(G.WB-G.WA))
    t.txt(150, 10, 'O tile 8×8 que cobre a base da mesma janela', 18, b=True)
    for i, H in enumerate(hs): t.txt(150+i*(g+8)+g//2, 56, f'{G.HZ/H*3.5:.0f} m', 15, a='mm')
    n = set()
    for j, s in enumerate(ss):
        ang = math.degrees(math.atan(G.SMAG[s % 12]/120*G.F)); t.txt(12, 78+j*(g+8)+g//2, 'de frente' if s == 0 else f'{ang:.0f}° ' + ('esquerda' if s >= 12 else 'direita'), 15, a='lm')
        for i, H in enumerate(hs):
            L = math.log(H/G.HMN)/G.LSTEP; d, _ = cu(L, s, 0); p = tile(int(L)>>1, s, int((w-.12)*H//8), d, 64-38, 1); n.add(p.tobytes()); t.img(up(cor(p, 0), k), 150+i*(g+8), 78+j*(g+8))
    t.salva('03-um-tile'); print('  tiles diferentes na figura:', len(n), 'de', len(hs)*len(ss))

# ---------------------------------------------------------------- 3. V x U
VC = {0: (176, 64, 48), 1: (60, 90, 140), 2: (90, 130, 190), 3: (240, 220, 120), 4: (20, 20, 20), 5: (230, 230, 230), 6: (50, 110, 110), 7: (150, 150, 150), 8: (90, 170, 255), 9: (250, 170, 60), 10: (130, 40, 30), 11: (110, 30, 24), 12: (130, 40, 30), 13: (70, 160, 120), 14: (220, 120, 180), 15: (200, 200, 120)}
UC = {0: (176, 64, 48), 1: (240, 220, 120), 2: (60, 90, 140), 3: (90, 130, 190), 4: (20, 20, 20), 9: (90, 170, 255)}
def vxu():
    p = POSE; tl, pl = G.frame_tiles(o, *p); cs = G.columns(*p); k = 14; g = 8*k; ex = []
    want = []                                            # tiles do quadro com bastante detalhe, um por coluna, bem espalhados
    for x, c in enumerate(cs):
        if not c or c['cut']: continue
        v = o['vu'][c['var'], c['s'], c['L'] >> 1]
        for t in range(1, v[15]):
            q = o['wu'][o['pu'][o['sets'][c['s']], v[t], o['ucode'][c['d'], c['u']]]]
            if (q == 0).any(): continue
            want.append((len(np.unique(q))*20+(np.diff(q, axis=0) != 0).sum()+(np.diff(q, axis=1) != 0).sum(), x, t, c, q))
    want.sort(key=lambda w: -w[0])
    for w in want:
        if all(abs(w[1]-e[1]) > 3 for e in ex): ex.append(w)
        if len(ex) == 4: break
    T = Tela(60+3*(g+70)+30, 74+len(ex)*(g+18)); X = [20, 20+g+70, 20+2*(g+70)]
    for x, s, s2 in zip(X, ('código V', 'código U', 'tile da ROM'), ('altura, inclinação, linha', 'compressão, textura', '[V][U] → número')): T.txt(x, 12, s, 17, b=True); T.txt(x, 38, s2, 12, DIM)
    for j, (_, x, t, c, q) in enumerate(ex):
        y = 66+j*(g+18); v = G.vup((c['L'] >> 1)*2+1, c['s'], t, c['var'])[0]; u = G.umask([c['d']], [c['u']])[0]
        T.img(up(np.array([[VC[int(z)] for z in r] for r in v]), k), X[0], y); T.img(up(np.array([[UC[int(z)] for z in u[0]]]*8), k), X[1], y); T.img(up(cor(q, c['pal']), k), X[2], y)
        T.txt((X[0]+g+X[1])//2, y+g//2, '×', 34, a='mm'); T.txt((X[1]+g+X[2])//2, y+g//2, '=', 34, a='mm')
    T.salva('04-v-vezes-u')

# ---------------------------------------------------------------- 4. dicionario
def dicionario():
    t = Tela(2*1024+30, 1024+50)
    for i, (b, n) in enumerate(((G.BOOK[0], f"Livro de cima: {len(o['wu'])} tiles de fachada, telhado e céu"), (G.BOOK[1], f"Livro de baixo: {len(o['wl'])} de vitrine + {len(o['tf'])} de chão"))):
        p = np.full(16384, 1); sp = G.TP[2] if i == 0 else np.concatenate([G.TP[0], G.TP[1]]); p[:len(sp)] = np.where(np.asarray(sp) == 3, 3, 1); c = RGB[np.array(G.PAL)[p[:, None, None]*4+b]]
        t.img(c.reshape(128, 128, 8, 8, 3).transpose(0, 2, 1, 3, 4).reshape(1024, 1024, 3), 10+i*1034, 44); t.txt(10+i*1034, 10, n, 20, b=True)
    t.salva('05-dicionario')
    t = Tela(2*(24*8*3)+30, 12*8*3+50)
    for i, (l, n, r) in enumerate(((o['wu'], 'Fachada (ampliado)', 40), (o['tf'], 'Chão (ampliado)', 41))):
        g = np.random.default_rng(r).choice(len(l), 24*12, False); t.txt(10+i*586, 12, n, 17, b=True)
        m = np.zeros((12*8, 24*8, 3), np.uint8)
        for a, q in enumerate(sorted(g)): y, x = divmod(a, 24); m[y*8:y*8+8, x*8:x*8+8] = cor(l[q], 1) if i == 0 else RGB[np.array(G.PAL)[(3 if not (l[q] == 2).any() else 1)*4+G.encode(l[q][None], np.array([not (l[q] == 2).any()]))[0]]]
        m = up(m, 3); m[::24] = m[::24]//2; m[:, ::24] = m[:, ::24]//2; t.img(m, 10+i*586, 44)
    t.salva('06-dicionario-zoom')

# ---------------------------------------------------------------- 5. exato x ROM
def exato(px, py, a):
    """o mesmo cenario com um raio por PIXEL e sem nenhum arredondamento de tabela (cores NES)"""
    x = np.arange(256)-127.5; an = a*math.pi/128; rx, ry = math.cos(an)-x/G.F*math.sin(an), math.sin(an)+x/G.F*math.cos(an); X, Y = px/256, py/256; im = np.zeros((240, 256), int)
    for i in range(256):
        cx, cy = int(X), int(Y); sx, sy = (1 if rx[i] > 0 else -1), (1 if ry[i] > 0 else -1); ax, ay = 1/max(abs(rx[i]), 1e-9), 1/max(abs(ry[i]), 1e-9); tx, ty = ((cx+1-X) if sx > 0 else X-cx)*ax, ((cy+1-Y) if sy > 0 else Y-cy)*ay
        while True:
            if tx < ty: cx += sx; z, e = tx, 0; tx += ax
            else: cy += sy; z, e = ty, 1; ty += ay
            v = G.GRID[cy, cx]
            if v >= 128: break
        r = np.arange(120)+.5; qx, qy = X+G.EYE/r*(G.F*math.cos(an)-x[i]*math.sin(an)), Y+G.EYE/r*(G.F*math.sin(an)+x[i]*math.cos(an))
        gx, gy = (np.hypot(G.EYE/r*s, G.EYE/r**2*abs(G.F*c+x[i]*d)) for s, c, d in ((abs(math.sin(an)), math.cos(an), -math.sin(an)), (abs(math.cos(an)), math.sin(an), math.cos(an))))
        f = G.fcompose(G.zones(qx % 10+10, gx), G.zones(qy % 10+10, gy)); low = f.copy(); pal = np.where(f == 2, G.YEL, 0); hi = np.zeros(120, int); ph = np.zeros(120, int)
        if v != G.MISS:
            h = G.HZ/z; L = math.log(max(h, G.HMN)/G.HMN)/G.LSTEP; u = (Y+z*ry[i]) % 1 if e == 0 else (X+z*rx[i]) % 1
            if (rx[i] < 0) if e == 0 else (ry[i] > 0): u = 1-u
            sl = abs((x[i]*0+1)*(math.sin(an) if e == 0 else math.cos(an))/G.F/(rx[i] if e == 0 else ry[i])); inv = abs(rx[i] if e == 0 else ry[i]); dd = z/G.F/inv; d = int(np.clip(round(math.log(dd/G.DMIN)/math.log(G.DMAX/G.DMIN)*31), 0, 31))
            um = G.umask([d], [(u+.5*G.DVAL[d])*256-.5])[:, :, 3:4]; tt = np.arange(15); vr = v >> 2 & 1; pp = (v >> 3 & 3) if e == 0 else (v & 3)
            V = G.vlow(np.full(15, L), np.zeros(15, int), tt)[:, :, :1]; c = G.wcompose(V, um.repeat(15, 0), False).ravel(); m = V.ravel() != 7; low[m] = c[m]; pal[m] = pp
            V = G.vup(np.full(15, L), np.zeros(15, int), tt, np.full(15, vr))[:, ::-1, :1]; hi = G.wcompose(V, um.repeat(15, 0), True).ravel(); ph[:] = pp
        C = np.array(G.PAL)
        def nes(k, p): return np.where(k == 0, carro.CEU, np.where(k == 1, 0x0f, np.where(k == 3, 0x2d, np.where(k == 4, 0x10, C[p*4+1]))))
        im[120:, i] = nes(low, pal); im[:120, i] = nes(hi, ph)[::-1]
    return im
def comparar():
    A, B = exato(*POSE), G.render(o, *POSE); k = 2; t = Tela(3*(512+10)+10, 480+50); D = np.where((A != B)[..., None], np.array([255, 60, 60]), RGB[B]//4)
    for i, (m, n) in enumerate(((RGB[A], 'Raio por pixel, sem arredondar (PC)'), (RGB[B], 'Tiles prontos (ROM)'), (D, f'Pixels diferentes: {100*(A != B).mean():.1f}%'))): t.img(up(m, k), 10+i*522, 42); t.txt(10+i*522, 12, n, 17, b=True)
    t.salva('07-exato-x-rom'); ps = G.poses(60, 991); e = [100*(exato(*p) != G.render(o, *p)).mean() for p in ps]; print('  60 posicoes sorteadas: diferenca media %.1f%%, mediana %.1f%%, pior %.1f%%' % (np.mean(e), np.median(e), max(e)))

# ---------------------------------------------------------------- 6. chao
def chao():
    p = POSE; A, B = G.floor_codes(o, *p); gr = np.array(G.GROUPS)[:, None]; h = int(G.sector(p[2])); im = []
    zc = np.zeros((16, 3), np.uint8); zc[[0, 8]] = (175, 175, 175); zc[[3, 11]] = (80, 80, 80); zc[[4, 12]] = (235, 160, 40)
    m = lambda t: t.transpose(0, 2, 1, 3, *range(4, t.ndim)).reshape(120, 256, *t.shape[4:])
    im = [zc[m(o['fb'][gr, 0, A])], zc[m(o['fb'][gr, 1, B])]]; q = o['tf'][o['pf'][gr, A, B]]; yel = (q == 2).any((2, 3)); g = G.encode(q.reshape(-1, 8, 8), ~yel.ravel()).reshape(q.shape); im.append(RGB[np.array(G.PAL)[np.where(yel, 1, 3)[..., None, None]*4+g].transpose(0, 2, 1, 3).reshape(120, 256)])
    t = Tela(3*522+10, 240+76)
    for i, (a, n, s) in enumerate(zip(im, ('Código do 1º eixo', 'Código do 2º eixo', 'Tile final [código 1][código 2]'), ('faixas de uma rua (coordenada '+('y' if h else 'x')+')', 'faixas da rua que cruza (coordenada '+('x' if h else 'y')+')', f"escolhido entre {len(o['tf'])} tiles de chão"))): t.txt(10+i*522, 10, n, 17, b=True); t.txt(10+i*522, 36, s, 14, DIM); t.img(up(a, 2), 10+i*522, 64)
    t.salva('08-chao')

# ---------------------------------------------------------------- 7. livros e paletas por tile
def livros():
    p = POSE; tl, pl = G.frame_tiles(o, *p); im = up(quadro(p), 2).astype(float); im[:240] = im[:240]*.72+np.array([40, 60, 110])*.28; im[240:] = im[240:]*.72+np.array([110, 60, 30])*.28; im[238:242] = (255, 255, 80); im[::16] *= .8; im[:, ::16] *= .8
    pc = np.array([RGB[0x16], RGB[0x27], RGB[0x07], RGB[0x21]]); m = up(pc[pl], 16).copy(); m[::16] = m[::16]//2; m[:, ::16] = m[:, ::16]//2; t = Tela(2*522+10, 480+50)
    t.txt(10, 12, 'Dois livros de 16384 tiles, trocados no meio da tela', 17, b=True); t.txt(532, 12, 'Paleta de cada tile (ExRAM do MMC5)', 17, b=True); t.img(im, 10, 42); t.img(m, 532, 42); t.salva('09-livros-e-paletas')

# ---------------------------------------------------------------- 8. sprites
def sprites():
    sp = list(carro.SPAL); zs = [1, 3, 5, 6, 7, 8, 9]; cw = 118; hs = []; rows = []
    def vista(v, w, var=0, spal=sp):
        im = np.full((240, 256), -1); objetos.paint(im, OB, v, 128, False, spal, var); return im[:, 128-w//2:128+w//2]
    for z in zs:
        r = [vista(OB['car'][z*9+a], cw) for a in range(9)]; ys = np.nonzero(np.any([(q >= 0).any(1) for q in r], 0))[0]; rows.append((z, [q[ys[0]:ys[-1]+1] for q in r]))
    H = sum(len(r[0])+10 for _, r in rows); t = Tela(90+9*cw, 76+H); t.txt(10, 10, 'Carro: 9 ângulos × 12 distâncias (aqui 7), o resto é espelho', 18, b=True)
    for a in range(9): t.txt(90+a*cw+cw//2, 56, f'{a*22.5:g}°', 15, a='mm')
    y = 74
    for z, r in rows:
        t.txt(10, y+len(r[0])//2, f'{objetos.ZCAR[z]*3.5:.0f} m', 15, a='lm')
        for a, q in enumerate(r): t.img(np.where((q >= 0)[..., None], RGB[np.maximum(q, 0)], np.array([96, 98, 104])), 90+a*cw, y)
        y += len(r[0])+10
    t.salva('10-carro'); s2 = list(sp); s2[9:12] = objetos.FOOTPAL; w = 60; k = 2; n = (objetos.NPH+1)*objetos.MYAW; z = 6; t = Tela(110+7*(w*k+4), 60+5*0+0+5*190); t.txt(10, 10, 'Personagem: 5 ângulos × (parado + 6 fases da corrida) × 10 distâncias', 18, b=True); y = 50
    for a in range(5):
        r = [vista(OB['man'][z*n+(f*objetos.MYAW)+a], w, 0, s2) for f in range(7)]; ys = np.nonzero(np.any([(q >= 0).any(1) for q in r], 0))[0]; t.txt(10, y+70, f'{a*45}°', 16)
        for f, q in enumerate(r): q = q[ys[0]:ys[-1]+1]; t.img(up(np.where((q >= 0)[..., None], RGB[np.maximum(q, 0)], np.array([120, 122, 128])), k), 110+f*(w*k+4), y)
        y += (ys[-1]-ys[0]+1)*k+8
    t.im = t.im.crop((0, 0, t.im.width, y)); t.salva('11-personagem')
if __name__ == '__main__':
    for f in (raios, fachadas, umtile, vxu, dicionario, comparar, chao, livros, sprites):
        if len(sys.argv) < 2 or f.__name__ in sys.argv[1:]: f()
