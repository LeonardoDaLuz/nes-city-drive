"""grava um video com som: a pe', entra no carro, volta no quarteirao com transito, sai e anda.  So' apertando botoes.
uso (na raiz do projeto): video.py core.so nes-city-drive.nes x saida.mp4"""
import sys, subprocess, math, os; sys.path.insert(0, 'tools'); OUT = sys.argv[4]
__file__ = 'tools/testrua.py'; src = open(__file__).read(); src = src[:src.index("PART = os.environ")]; exec(compile(src, __file__, 'exec'))
class AV(C.Structure): _fields_ = [('g', C.c_uint*4), ('a', C.c_float), ('fps', C.c_double), ('rate', C.c_double)]
av = AV(); core.retro_get_system_av_info(C.byref(av)); print('fps', av.fps, 'som', av.rate); pcm = open(OUT+'.pcm', 'wb'); ns = [0]; rec = [False]
@AUB
def som(p, n):
    if rec[0]: pcm.write(C.string_at(p, n*4)); ns[0] += n
    return n
@AUD
def som1(a, b):
    if rec[0]: pcm.write(int(a).to_bytes(2, 'little', signed=True)+int(b).to_bytes(2, 'little', signed=True)); ns[0] += 1
core.retro_set_audio_sample_batch(som); core.retro_set_audio_sample(som1); run(60); im = image(); h, w = im.shape[:2]
ff = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{w}x{h}', '-r', str(av.fps), '-i', '-', '-vf', 'scale=iw*4:ih*4:flags=neighbor', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '16', '-pix_fmt', 'yuv420p', OUT+'.v.mp4'], stdin=subprocess.PIPE)
rec[0] = True; T = [0]; folha = []; log = []; seen = set()
def q(keys, n=1):
    held.clear(); held.update(keys)
    for _ in range(n):
        run(1); a = image(); ff.stdin.write(a.tobytes())
        if T[0] % 150 == 0: folha.append(a)
        if ram('mode') not in seen: seen.add(ram('mode')); log.append((round(T[0]/av.fps, 1), 'modo', ram('mode')))
        T[0] += 1
def rumo(tx, ty):                                        # quanto falta girar (unidades de 256) e distancia
    x, y = car(); return (math.atan2(ty-y, tx-x)*128/math.pi-ram('angle')+128) % 256-128, math.hypot(tx-x, ty-y)
def frente():                                            # carro do transito mais perto, na frente, no caminho
    x, y = car(); a = ram('angle')*math.pi/128; d = 9
    for i in range(10):
        u, v = ram('tpxl', i)/256+ram('tpxh', i)-x, ram('tpyl', i)/256+ram('tpyh', i)-y; z = u*math.cos(a)+v*math.sin(a); l = -u*math.sin(a)+v*math.cos(a)
        if z > 0 and abs(l) < .55: d = min(d, z)
    return d
def vai(tx, ty, perto, pe=False, lim=1500, vmax=200):
    t0 = T[0]
    while T[0]-t0 < lim:
        e, d = rumo(tx, ty)
        if d < perto: return True
        k = {7} if e > 5 else {6} if e < -5 else set()
        if pe: k |= {4} if abs(e) < 30 else set()
        else: f = frente(); v = ram('spd'); k |= {5} if f < 1.5 and v > 8 else set() if f < 2.2 or v > (vmax if abs(e) < 25 else 90) else {4}
        q(k, 3)
    log.append(('nao chegou', tx, ty, car())); return False
q([], 60); q([6], 40); q([], 30); q([7], 80); q([], 40); q([6], 40)
px, py = ram('pkx')/256+ram('pkx', 1), ram('pky')/256+ram('pky', 1); log.append(('carro', px, py, 'eu', car()))
vai(px-.75, py+.35, .3, True, 500); q([], 20); n = 0
while ram('mode') == 1 and n < 6: q([3], 8); q([], 30); n += 1
while ram('mode') != 0 and n < 200: q([], 6); n += 1
log.append((round(T[0]/av.fps, 1), 'dirigindo', ram('mode'), car())); q([], 30)
for p in ((16.55, 18.3, .7), (17.6, 16.6, .7), (20.5, 16.5, .7), (24, 16.5, .8), (25.4, 17.8, .7), (25.5, 21, .8), (25.5, 24.2, .8), (24.2, 25.4, .7), (20.5, 25.5, .8), (18, 25.5, .8), (16.6, 24.2, .7), (16.5, 21.5, .7)):
    ok = vai(*p); log.append((round(T[0]/av.fps, 1), p[:2], ok))
q([5], 20); q([], 20); n = 0
while ram('mode') == 0 and n < 8: q([3], 8); q([], 40); n += 1
while ram('mode') != 1 and n < 200: q([], 6); n += 1
log.append((round(T[0]/av.fps, 1), 'a pe', ram('mode'), car())); q([], 40); q([7], 50); q([4], 110); q([6], 60); q([4], 90); q([], 60)
rec[0] = False; ff.stdin.close(); ff.wait(); pcm.close(); print(*log, sep='\n'); s = np.fromfile(OUT+'.pcm', np.int16); print('quadros', T[0], 'dur %.1f' % (T[0]/av.fps), 'som %.1f s' % (ns[0]/av.rate), 'pico', abs(s.astype(int)).max(), 'rms', round(float(np.sqrt((s.astype(float)**2).mean()))), 'cortado', int((abs(s.astype(int)) > 32700).sum()))
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', OUT+'.v.mp4', '-f', 's16le', '-ar', str(int(av.rate)), '-ac', '2', '-i', OUT+'.pcm', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '160k', '-shortest', '-movflags', '+faststart', OUT], check=True); os.remove(OUT+'.v.mp4'); os.remove(OUT+'.pcm')
folha += [folha[-1]*0]*(-len(folha) % 6); Image.fromarray(np.vstack([np.hstack(folha[i:i+6]) for i in range(0, len(folha), 6)])).save(OUT.replace('.mp4', '_folha.png'))
