"""Figuras do README que saem da ROM rodando num nucleo libretro: sprites que piscam, copias no fundo e carro dirigido.
uso: figuras_rom.py tools/testes/nucleos/mesen_libretro.so nes-city-drive.nes -> docs/img/12-*.png, 13-*.png"""
import os, sys; sys.path.insert(0, 'tools'); sys.argv += ['x']*(4-len(sys.argv))
src = open('tools/testrua.py').read()
__file__ = 'tools/testrua.py'; exec(compile(src[:src.index("PART = os.environ")], __file__, 'exec'))
import figuras as Fg; from simrua import RGB
def semcopias(e, bank, pg):
    global copias; c = copias; copias = lambda e, b: e
    try: return overlay(e, bank, pg)[0]
    finally: copias = c
best = None; run(60)
for x, y, a, m in ((16.5, 22, 192, 0), (15.5, 12, 64, 0), (20, 16.5, 0, 0), (16, 20, 192, 1), (12, 15.5, 128, 1), (6.5, 20, 192, 0)):
    held.clear(); setb('mode', m); ent(int(x*256), int(y*256), a, False); setb('chh', a); setb('dcam', 255); run(20)
    for i in range(110):
        run(5); b = ram('live')
        if not ram('bfk', b) or b not in BUF: continue
        p = snap(b)[0]; e = expect(p); k = [f(e.copy(), b, g) for f in (semcopias, lambda *q: overlay(*q)[0]) for g in (0, 1)]; d0, d1 = (k[0] != k[1]).sum(), (k[2] != k[3]).sum()
        if diff(image(), p).any(): continue              # so' vale quadro que bate com a tela do emulador
        if best is None or d0-d1 > best[0]: best = (d0-d1, k, d0, d1, p)
_, k, d0, d1, p = best; print('pose', p, 'pixels que piscam: sem copia', d0, 'com copia', d1); T = Fg.Tela(3*522+10, 2*290+50); H = 128
T.txt(10, 12, 'Consecutive TV frames: the NES shows only 8 sprites per scanline, so the cars take turns', 17, b=True)
for r, (u, v, n) in enumerate(((k[0], k[1], f'Without the copy: {d0} flickering pixels'), (k[2], k[3], f'With the background copy: {d1} flickering pixels'))):
    D = np.where((u != v)[..., None], np.array([255, 60, 60]), RGB[u]//4)
    for c, (m, t) in enumerate(((RGB[u], n+' (turn A)'), (RGB[v], 'turn B'), (D, 'what changes between A and B'))): T.txt(10+c*522, 46+r*290, t, 15, Fg.DIM); T.img(Fg.up(m[88:88+H], 2), 10+c*522, 68+r*290)
T.im = T.im.crop((0, 0, T.im.width, 68+290+2*H+10)); T.salva('12-sprites-sem-pisca')
q = CP_[0]; e = expect((int(16.5*256), int(23*256), 192)); a = np.full((240, 256), 0x00); b = np.full((240, 256), 0x00); a = gen.carro.apply(a, CB_, q); full = e.copy(); full = gen.carro.apply(full, CB_, q)
for x, y, t, pp in q['sp'][::-1]:
    g = np.vstack(CT_[t:t+2]); g = g[:, ::-1] if pp & 64 else g
    for r in range(16):
        for c in range(8):
            if g[r, c]: b[y+r, x+c] = full[y+r, x+c] = gen.carro.SPAL[(pp & 3)*4+g[r, c]]
T = Fg.Tela(3*400+10, 3+4*96+60)
for i, (m, t) in enumerate(((a, f"Body: {len(q['bg'])} background tiles"), (b, f"Edges and tail lights: {len(q['sp'])} sprites"), (full, 'Together'))): T.txt(10+i*400, 12, t, 17, b=True); T.img(Fg.up(RGB[m[108:204, 80:176]], 4), 10+i*400, 46)
T.salva('13-carro-dirigido')
