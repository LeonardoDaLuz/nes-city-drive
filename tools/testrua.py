#!/usr/bin/env python3
"""Testa nes-city-drive.nes num core libretro: compara cada pixel com o simulador, parado e andando.
uso: testrua.py core.so rom.nes saida.png (PART=poses0|poses1|pe0..n|troca0..n|anda0..n)
A ROM de teste marca a PRG-RAM como bateria, so' para o core deixar ler os sprites."""
import genrua as gen, math, os, sys
exec(compile(open(os.path.dirname(os.path.abspath(__file__))+'/nucleo.py').read(), 'nucleo', 'exec'))
from PIL import Image
CM = {}; CACHE = {}
OB = gen.objetos.build('build/rua/obj.pkl'); CH = np.zeros((512, 64, 8, 8), np.uint8); CT_, CP_, CB_ = gen.carro.build(); CH[4:6] = CT_.reshape(2, 64, 8, 8); CH[6:6+OB['manchr'].shape[1]] = OB['manchr'][0]; _c = OB['carchr'].reshape(-1, 64, 8, 8); CH[256:256+len(_c)] = _c      # paginas de 1 KB, 512...
core.retro_get_memory_size.restype = C.c_size_t; core.retro_get_memory_data.argtypes = [C.c_uint]; core.retro_get_memory_size.argtypes = [C.c_uint]
def setb(n, v, i=0): mem()[lab[n]+i] = int(v) & 255
def set16(n, v, i=0): setb(n, v, i); setb(n, int(v) >> 8, i+1)
def ent(x, y, a, off=True):                      # poe o carro/personagem onde a camera fique em (x, y)
    if off: x, y = x+int(gen.OFF[a]), y+int(gen.OFF[(a-64) & 255])
    for n, v in (('carx', x), ('cary', y)): setb(n, 0); set16(n, v, 1)
    for n, v in (('angle', a), ('angf', 0), ('spd', 0), ('steer', 0), ('rev', 0), ('exitrq', 0)): setb(n, v)
def semtransito():                              # tira o transito do caminho (testes antigos)
    for i in range(10): setb('tpxh', 60, i); setb('tpyh', 60, i); setb('tv', 0, i); setb('tarc', 0, i); setb('ttx', 9, i); setb('tdh', 60, i); setb('tdl', 0, i); setb('tlk', 9, i)
def poke(x, y, a): setb('mode', 0); ent(x, y, a)
def oam(bank, pg):
    w = C.cast(core.retro_get_memory_data(0), C.POINTER(C.c_uint8)); assert core.retro_get_memory_size(0) >= 0x4000; b = bank*0x2000+0x800+pg*256
    return [[w[b+4*i+j] for j in range(4)] for i in range(64)]
def expect(p):
    if p not in CACHE: CACHE[p] = gen.render(VQ, *p)
    return CACHE[p]
BOOKS = []; BUF = {}; _run = run
def run(n):
    """guarda o buffer pronto (upbank) enquanto ele espera o envio: depois da troca o jogo ja' escreve nele o quadro seguinte"""
    for _ in range(n):
        _run(1)
        if ram('state'):
            b = ram('upbank'); w = np.ctypeslib.as_array(C.cast(core.retro_get_memory_data(0), C.POINTER(C.c_uint8)), (0x8000,)); BUF[b] = [w[b*0x2000+o:][:480].reshape(15, 32).astype(int) for o in (0x1e0, 0x5e0)]
def copias(e, bank):
    """copias dos carros no fundo: le os tiles da PRG-RAM e desenha os que sao das paginas delas"""
    if not BOOKS:
        c = np.fromfile('build/rua/chr.bin', np.uint8).reshape(-1, 2, 8)[:16384]; b = np.unpackbits(c, axis=2).reshape(-1, 2, 8, 8); BOOKS.append(b[:, 0]+2*b[:, 1]); BOOKS.append(int(open('build/rua/extra.inc').read().split('UNHI = ')[1].split()[0]))
    if bank not in BUF: return e
    L, X = BUF[bank]; hi = BOOKS[1]
    for r, k in zip(*np.nonzero(((X & 63) >= hi) & ((X & 63) < hi+2*gen.fundo.NG))): e[120+8*r:128+8*r, 8*k:8*k+8] = np.array(gen.PAL)[(X[r, k] >> 6)*4+BOOKS[0][(X[r, k] & 63) << 8 | L[r, k]]]
    return e
def overlay(e, bank, pg):
    """desenha uma pagina de sprites com o limite de 8 por linha"""
    e = gen.carro.apply(e, CB_, CP_[ram('poseb', bank)-1]) if ram('poseb', bank) else e.copy(); e = copias(e, bank); n = np.zeros(300, int); top = np.zeros(e.shape, bool); sp = list(gen.carro.SPAL); sp[9:12] = [ram('bp1', bank), ram('bp2', bank), ram('bp3', bank)]; bk = [ram('slotb', 8*bank+i)+(0 if i < 2 else 256) for i in range(8)]
    for y, t, a, x in oam(bank, pg):
        if y >= 239: continue
        g = CH[bk[(t & 1)*4+(t >> 6)]][t & 62:][:2].reshape(16, 8); g = g[:, ::-1] if a & 64 else g
        for r in range(16):
            if y+1+r >= 240: continue
            n[y+1+r] += 1
            if n[y+1+r] > 8: continue
            for c in range(8):
                if g[r, c] and x+c < 256 and not top[y+1+r, x+c]: top[y+1+r, x+c] = True; e[y+1+r, x+c] = sp[(a & 3)*4+g[r, c]]
    return e, n.max()
def cmpimg(img, e):
    k = img.astype(int) @ [65536, 256, 1]; bad = np.zeros(e.shape, bool)
    for c in np.unique(e):
        c = int(c); m = e == c
        if c not in CM and m.sum() >= 40 and not ram('bfk', ram('live')):   # so' aprende cor sem alternancia
            u, q = np.unique(k[m], return_counts=True)
            if q.max() > .95*m.sum(): CM[c] = int(u[q.argmax()])
        if c in CM: bad |= m & (k != CM[c])
    bad[0, :24] = False; return bad              # 3 primeiros tiles da scanline 0: limitacao do MMC5
def diff(img, p, still=True):
    if still:                                    # parado: vale a pagina A ou, se alternando, a B
        k = ram('live'); return min((cmpimg(img, overlay(expect(p), k, g)[0]) for g in range(1+ram('bfk', k))), key=lambda b: b.sum())
    bad = cmpimg(img, copias(expect(p).copy(), ram('live'))); bad[112:216, 88:168] &= ram('mode') != 0      # em movimento nao confere o carro dirigido
    for y, t, a, x in [o for k in (0, 1) for g in (0, 1) for o in oam(k, g)]:
        if y < 239: bad[max(0, y-15):y+33, max(0, x-16):x+24] = False
    return bad
def snap(k):
    b = [ram('snap', 16*k+11-i) for i in range(12)]+[ram('snap', 16*k+12)]; return (b[1]+256*b[2], b[4]+256*b[5], b[12]), (b[7]/256+b[8], b[10]/256+b[11])
def car(): return tuple((ram(n, 0)/65536+ram(n, 1)/256+ram(n, 2)) for n in ('carx', 'cary'))
def livre(x, y, r=.31): return not gen.SOLID[[int(y-r), int(y-r), int(y+r), int(y+r)], [int(x-r), int(x+r), int(x-r), int(x+r)]].any()
class Rec:
    """anota cada quadro logico e confere que cada tela exibida e' um deles, inteiro"""
    def __init__(s): s.h = [snap(0), snap(1)]; s.tot = s.torn = s.n = 0; s.bad = []
    def run(s, n, chk=7):
        for i in range(n):
            run(1); s.n += 1; s.h += [q for q in (snap(0), snap(1)) if q not in s.h[-4:]]
            if s.n % chk == 0:
                s.tot += 1; img = image(); r = [int(diff(img, p, False).sum()) for p, _ in s.h[-7:]]
                if min(r): s.torn += 1; s.bad.append((s.h[-1], min(r)))
PART = os.environ.get('PART', 'poses0'); ims = []; run(100); print('tela', image().shape, 'pose', pose(), 'quadros', ram('frames'), 'vbl', ram('vbl'), 'estado', ram('state'))
if PART.startswith('poses'):
    fps = []; wrong = []; ps = [(4096, 7296, 192)]+gen.poses(160, 77)[int(PART[5:])::2]
    for n, p in enumerate(ps):
        poke(*p); run(20); f0, v0 = ram('frames'), ram('vbl'); run(30); fps.append(60*((ram('frames')-f0) & 255)/((ram('vbl')-v0) & 255)); b = diff(image(), p); assert pose() == p, (pose(), p)
        if b.any(): wrong.append((p, int(b.sum()), np.unique(np.nonzero(b)[0])[[0, -1]].tolist(), np.unique(np.nonzero(b)[1]//8)[:8].tolist()))
        if n % 9 == 0: ims.append(image())
    print(f'{len(ps)} poses: {len(wrong)} com erro', *wrong[:6], sep='\n  '); print('fps: min %.1f media %.1f max %.1f' % (min(fps), np.mean(fps), max(fps)))
elif PART.startswith('pe'):                      # a pe', parado, com o carro em volta: tela inteira com sprites
    g = np.random.default_rng(int(PART[2:])); wrong = []; perto = mx = fl = vis = 0; fps = []; N = 0
    while N < 70:
        x, y = g.uniform(1.5, 30.5, 2); a = int(g.integers(256)); d, t = g.uniform(.45, 5) if g.random() < .8 else g.uniform(5, 14), g.uniform(0, 6.28); cx, cy = x+d*math.cos(t), y+d*math.sin(t); p = (int(x*256)-int(gen.OFF[a]), int(y*256)-int(gen.OFF[(a-64) & 255]), a)
        if not (livre(x, y) and 1.4 < cx < 30.6 and 1.4 < cy < 30.6 and livre(cx, cy)): continue
        N += 1; q = p; setb('mode', 1); ent(int(x*256), int(y*256), a, False); set16('pkx', int(cx*256)); set16('pky', int(cy*256)); setb('cang', g.integers(256)); held.clear(); run(24+N % 2)
        f0, v0 = ram('frames'), ram('vbl'); run(30); fps.append(60*((ram('frames')-f0) & 255)/((ram('vbl')-v0) & 255)); p = snap(ram('live'))[0]; D = math.hypot(p[0]/256-x, p[1]/256-y); assert D < 1.99 and p[2] == a and livre(p[0]/256, p[1]/256, .05), (p, q, D); perto += D < 1.94; assert D < 1.94 or p == q, (p, q); img = image(); b = diff(img, p); k = ram('live'); fl += ram('bfk', k); vis += ram('seen') & 1; mx = max(mx, overlay(expect(p), k, 0)[1])
        if b.any(): wrong.append((p, int(b.sum()), ram('bfk', k), np.unique(np.nonzero(b)[0])[[0, -1]].tolist(), np.unique(np.nonzero(b)[1])[[0, -1]].tolist()))
        if ram('seen') & 1 and len(ims) < 12: ims.append(img)
    print(f'a pe: {N} posicoes, {len(wrong)} com erro; carro visivel em {vis}, alternando em {fl}, ate {mx} sprites numa linha; camera encurtada em {perto}; fps {min(fps):.1f}/{np.mean(fps):.1f}', *wrong[:5], sep='\n  ')
elif PART.startswith('gira'):                    # a pe', girando a camera em lugares apertados: ele nao pode sair do lugar
    for p in gen.poses(12, 3): poke(*p); run(20); diff(image(), p)
    g = np.random.default_rng(int(PART[4:])); N = 0; fail = []; R_ = Rec(); dmin = 9
    while N < 12:
        x, y = g.uniform(1.3, 30.7, 2)
        if not livre(x, y, .24) or (N % 3 and livre(x, y, .45)): continue        # 2 em 3: colado na parede
        N += 1; held.clear(); run(20); setb('mode', 1); a = int(g.integers(256)); ent(int(x*256), int(y*256), a, False); set16('pkx', int((x+(2 if x < 16 else -2))*256)); set16('pky', int(y*256)); setb('chh', a); run(30); c0 = car(); h0 = ram('chh'); held.add(6+N % 2)
        for k in range(28):
            R_.run(10); p, c = snap(ram('upbank')); D = math.hypot(p[0]/256-c0[0], p[1]/256-c0[1]); dmin = min(dmin, D); ims.append(image()) if len(ims) < 12 and k in (9, 18) and N < 9 else None
            if c != (round(c0[0]*256)/256, round(c0[1]*256)/256) or ram('chh') != h0: fail.append(('mexeu', c0, c)); break
            if not livre(p[0]/256, p[1]/256, .05) or D > 1.99: fail.append(('camera ruim', c0, p, D)); break
    print(f'gira: {N} lugares, falhas {len(fail)}; {R_.tot} telas, {R_.torn} quebradas; camera a no minimo {dmin:.2f}', *fail[:4], *R_.bad[:3], sep='\n  ')
elif PART.startswith('troca'):                   # vai ate' o carro, entra, dirige, sai
    g = np.random.default_rng(int(PART[5:])); done = 0; fail = []; t_in = []; poke(int(16.5*256), int(23.4*256), 192); run(20); [diff(image(), pose()) or 1 for _ in range(0)]
    for p in gen.poses(12, 3): poke(*p); run(20); diff(image(), p)
    while done < 9:
        x, y = g.uniform(1.5, 30.5, 2); a = int(g.integers(256)); ca = int(g.integers(256)); d, t = g.uniform(.45, .9), g.uniform(0, 6.28); cx, cy = x+d*math.cos(t), y+d*math.sin(t); q = [(u-gen.OFF[w]/256, v-gen.OFF[(w-64) & 255]/256) for u, v, w in ((x, y, a), (cx, cy, ca))]
        if not all(1.4 < u < 30.6 and 1.4 < v < 30.6 and livre(u, v, .34) for u, v in [(x, y), (cx, cy)]+q): continue
        held.clear(); run(60); assert ram('spd') == 0; setb('mode', 1); ent(int(x*256), int(y*256), a, False); set16('pkx', int(cx*256)); set16('pky', int(cy*256)); setb('cang', ca); run(25); R_ = Rec(); done += 1
        held.add(3); R_.run(16); held.clear(); n = 0; img = None
        while ram('mode') != 0 and n < 400: R_.run(5); n += 5; ims.append(image()) if len(ims) < 12 and n in (15, 60) else None
        t_in.append(n)
        if ram('mode') != 0: fail.append(('nao entrou', (x, y, a), (cx, cy, ca), ram('mode'))); continue
        R_.run(8); c = car(); assert abs(c[0]-cx) < .01 and abs(c[1]-cy) < .01 and ram('angle') == ca, (c, cx, cy)
        held.add(4); held.add(int(g.integers(6, 8))); R_.run(int(g.integers(30, 120))); held.clear(); held.add(3); R_.run(14); held.clear(); n = 0
        while ram('mode') != 1 and n < 300: R_.run(5); n += 5
        if ram('mode') != 1: fail.append(('nao saiu', car(), ram('angle'), ram('mode'))); continue
        R_.run(8); c = car(); k = ram('pkx')/256+ram('pkx', 1), ram('pky')/256+ram('pky', 1); D = math.hypot(c[0]-k[0], c[1]-k[1]); ims.append(image()) if len(ims) < 12 else None
        if not (livre(*c, .2) and livre(*k, .29) and .4 < D < .6): fail.append(('lugar ruim', c, k, D))
        held.add(4); R_.run(60); held.clear(); held.add(int(g.integers(4, 8))); R_.run(40); held.clear()
        if not livre(*car(), .2): fail.append(('andou para dentro', car()))
        if R_.torn: fail.append(('quebradas', R_.torn, R_.tot, R_.bad[:2]))
    print(f'troca: {done} idas ao carro, falhas {len(fail)}; vblanks ate dirigir {t_in}', *fail[:5], sep='\n  ')
else:                                            # dirigindo ao acaso
    for p in gen.poses(12, 3): poke(*p); run(20); diff(image(), p)
    g = np.random.default_rng(int(PART[4:])); poke(int(16.5*256), int(23.4*256), 192); run(20); R_ = Rec(); f0 = 0; preso = []; c0 = car(); nf = 0; last = ram('frames'); vm = nn = 0
    for _ in range(26):
        held.clear(); held.update((set([4] if g.random() < .72 else [5] if g.random() < .7 else [])|set([[], [6], [7]][g.integers(3)]))); n = int(g.integers(15, 100))
        for i in range(n): R_.run(1); nn += 1; nf += (ram('frames')-last) & 255; last = ram('frames'); vm = max(vm, ram('spd'))
        p, c = snap(ram('upbank')); ims.append(image()) if len(ims) < 6 else None
        assert livre(*c, .29) and livre(p[0]/256, p[1]/256, .29), (c, p); d = np.hypot(c[0]-p[0]/256, c[1]-p[1]/256); assert abs(d-gen.carro.DIST) < .02, d
        if math.hypot(c[0]-c0[0], c[1]-c0[1]) < .1:
            best = 0
            for k in (4, 5):
                a0 = car(); held.clear(); held.add(k); R_.run(100, 30); a1 = car(); best = max(best, math.hypot(a1[0]-a0[0], a1[1]-a0[1])); held.clear(); R_.run(70, 30)
            if best < .5: preso.append((c, round(best, 2)))
            last = ram('frames')
        c0 = car()
    print(f'dirigindo: {R_.tot} telas, {R_.torn} quebradas; {60*nf/nn:.1f} fps; vel. max {vm}; preso {preso}', *R_.bad[:5], sep='\n  ')
if len(ims) % 3: ims += [ims[-1]]*(3-len(ims) % 3)
Image.fromarray(np.vstack([np.hstack(ims[i:i+3]) for i in range(0, len(ims)//3*3, 3)])).save(sys.argv[3])
