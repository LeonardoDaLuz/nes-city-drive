"""Mede o pisca e confere o transito.  uso: testtraf.py core.so rom.nes saida.png (PART=pisca0..n|transito)"""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
src = open(os.path.dirname(os.path.abspath(__file__))+'/testrua.py').read(); exec(compile(src[:src.index("PART = os.environ")], 'testrua', 'exec'))
PART = os.environ.get('PART', 'pisca0'); g = np.random.default_rng(int('0'+PART.strip('abcdefghijklmnopqrstuvwxyz'))); run(100)
def tr(i): return ram('tpxl', i)/256+ram('tpxh', i), ram('tpyl', i)/256+ram('tpyh', i), ram('tth', i)
if PART.startswith('pisca'):
    out = {}; pr = []; C_ = (6, 16, 26)
    for modo in (0, 1):
        st = []; f0 = v0 = 0
        for n in range(26):                          # paradas ao longo das faixas, olhando no sentido da rua (+- um pouco a pe')
            c = C_[g.integers(3)]; t = g.uniform(7, 25); d = int(g.integers(4)); s = .5 if modo == 0 else g.uniform(-1.6, 1.6)
            x, y = {0: (t, c+s), 1: (c-s, t), 2: (t, c-s), 3: (c+s, t)}[d]; a = d*64+(0 if modo == 0 else int(g.integers(-30, 31))) & 255
            if not livre(x, y, .34) or any(abs(tr(i)[0]-x)+abs(tr(i)[1]-y) < 1.3 for i in range(10)): continue
            setb('mode', modo); ent(int(x*256), int(y*256), a, False); setb('chh', a); setb('dcam', 255); px = (x+2.5, y) if x < 16 else (x-2.5, y); set16('pkx', 60*256); set16('pky', 60*256); run(24)
            for k in range(7):
                run(11+k % 2); b = ram('live'); f0 += 11+k % 2; p = snap(b)[0]; vis = sum(ram('tsee', i) for i in range(10)); fl = ram('bfk', b)
                if fl: e = expect(p); A, na = overlay(e, b, 0); B, _ = overlay(e, b, 1); dif = A != B; j = dif[120:176, 96:160].sum(); q = int(dif.sum())
                else: q = j = 0; na = 0
                O = [o for o in oam(b, 0) if o[0] < 239]; st.append((vis, fl, q, int(j), na, int(fl and not any(o[2] & 8 for o in O))))
                if vis >= 1 and len(pr) < (8 if modo == 0 else 16) and k in (2, 5): pr.append((fl*q, [simcol(overlay(expect(p), b, 0)[0]), simcol(overlay(expect(p), b, 1)[0])] if fl else [image()]*2)) if 'simcol' in globals() else pr.append((q, [image(), (run(1), image())[1]]))
        s = np.array(st); v = s[:, 0] > 0; print(f"{'dirigindo' if modo == 0 else 'a pe'}: {len(s)} quadros, transito a vista em {v.mean():.0%}; piscando em {s[:, 1].mean():.0%} ({s[v, 1].mean():.0%} dos com transito); pixels que piscam: media {s[s[:, 1] > 0, 2].mean():.0f} max {s[:, 2].max()}, no carro do jogador media {s[s[:, 1] > 0, 3].mean():.0f}; ate {s[:, 4].max()} por linha; jogador sem prioridade (carro na frente dele) em {s[:, 5].mean():.0%}")
    R = [np.hstack(x[1]) for x in pr]; R += [R[-1]]*(-len(R) % 2); Image.fromarray(np.vstack([np.hstack(R[i:i+2]) for i in range(0, len(R), 2)])).save(sys.argv[3])
elif PART.startswith('choque'):                      # dirigindo ao acaso no meio do transito: ninguem pode atravessar ninguem
    for p in gen.poses(12, 3): poke(*p); run(20); diff(image(), p)              # aprende as cores parado
    poke(int(16.5*256), int(23.4*256), 192); run(20); fundo = []; toque = 0; anda = 0; c0 = car(); H = lambda a: (59+43*abs(math.cos(a*math.pi/128)), 59+43*abs(math.sin(a*math.pi/128))); par = 0; pmx = 0; R_ = Rec()
    for k in range(150):
        held.clear(); held.update((set([4]) if g.random() < .8 else set([5]))|set([[], [6], [7]][g.integers(3)]))
        for _ in range(int(g.integers(3, 12))):
            R_.run(6); c = car(); h = H(ram('angle')); anda += math.hypot(c[0]-c0[0], c[1]-c0[1]); c0 = c
            for i in range(10):
                x, y, a = tr(i); u = H(a); ox, oy = (h[0]+u[0])/256-abs(x-c[0]), (h[1]+u[1])/256-abs(y-c[1]); d = min(ox, oy)
                if d > 0: toque += 1
                if d > .12: fundo.append((k, i, round(d, 2), (x, y, a), c))
    print(f'choque: andou {anda:.0f} celulas, encostado em {toque} leituras, sobreposicao acima de 0.12 celula em {len(fundo)} (maior {max([f[2] for f in fundo]+[0])}); {R_.tot} telas, {R_.torn} quebradas', *fundo[:3], sep='\n  '); Image.fromarray(image()).save(sys.argv[3])
else:                                                # 3 minutos de transito, jogador parado na calcada
    run(int(g.integers(1, 90))); setb('rnd', g.integers(1, 256)); setb('mode', 1); ent(int(17.4*256), int(21.5*256), 192, False); mind = 9; fora = []; par = np.zeros(10, int); mx = 0; last = [tr(i) for i in range(10)]; dist = np.zeros(10); turn = 0; salto = []; f0, v = ram('frames'), 0; bat = []
    for k in range(1500):
        run(6); now = [tr(i) for i in range(10)]; v += 6
        for i in range(10):
            x, y, a = now[i]; h = abs(math.cos(a*math.pi/128)), abs(math.sin(a*math.pi/128)); hx, hy = .4*h[0]+.2*h[1], .4*h[1]+.2*h[0]
            if not livre(x, y, .25) or not (4 < x < 28 and 4 < y < 28): fora.append((k, i, x, y))
            s = math.hypot(x-last[i][0], y-last[i][1]); dist[i] += s; mx = max(mx, s); salto = salto+[(k, i, last[i], now[i])] if s > .6 else salto; par[i] = par[i]+1 if s < .001 else 0; turn = max(turn, par[i])
            for j in range(i):
                u, w, b = now[j]; hb = abs(math.cos(b*math.pi/128)), abs(math.sin(b*math.pi/128)); D = math.hypot(x-u, y-w); mind = min(mind, D)
                if abs(x-u) < hx+.4*hb[0]+.2*hb[1] and abs(y-w) < hy+.4*hb[1]+.2*hb[0]: bat.append((k, i, j, now[i], now[j]))
        last = now
    print(f'transito: {v/60:.0f} s; percurso por carro {np.round(dist).astype(int).tolist()} celulas; fora da rua {len(fora)}; batidas {len(bat)}; menor distancia {mind:.2f}; maior salto {mx:.2f}; parado no maximo {turn*.1:.1f} s', *fora[:3], *bat[:3], *salto[:3], sep='\n  '); Image.fromarray(image()).save(sys.argv[3])
