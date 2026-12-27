"""Abre a ROM num nucleo libretro sem janela: aperta botoes, le a RAM e a imagem.  O testrua.py executa este arquivo dentro dele."""
import ctypes as C, sys, numpy as np, genrua as gen; VQ = gen.build('build/rua/vq.npz')
import os; DBG = os.environ.get("DBG"); core = C.CDLL(sys.argv[1]); shot = {}; fmt = [0]; held = set()
ENV = C.CFUNCTYPE(C.c_bool, C.c_uint, C.c_void_p); VID = C.CFUNCTYPE(None, C.c_void_p, C.c_uint, C.c_uint, C.c_size_t)
AUD = C.CFUNCTYPE(None, C.c_int16, C.c_int16); AUB = C.CFUNCTYPE(C.c_size_t, C.c_void_p, C.c_size_t)
POL = C.CFUNCTYPE(None); INP = C.CFUNCTYPE(C.c_int16, C.c_uint, C.c_uint, C.c_uint, C.c_uint)
class Info(C.Structure): _fields_ = [('path', C.c_char_p), ('data', C.c_char_p), ('size', C.c_size_t), ('meta', C.c_char_p)]
DIR = C.c_char_p(sys.argv[1].rsplit('/', 1)[0].encode())
@ENV
def env(cmd, d):
    if DBG: print("env", cmd, flush=True)
    cmd &= 0xffff
    if cmd == 10: fmt[0] = C.cast(d, C.POINTER(C.c_int))[0]; return True
    if cmd in (9, 31): C.cast(d, C.POINTER(C.c_char_p))[0] = DIR.value; return True
    return False
@VID
def vid(p, w, h, pitch):
    if p: shot['f'] = (C.string_at(p, pitch*h), w, h, pitch)
@INP
def inp(port, dev, idx, i): return int(port == 0 and i in held)
keep = [AUD(lambda a, b: None), AUB(lambda p, n: n), POL(lambda: None)]
core.retro_set_environment(env); core.retro_init(); core.retro_set_video_refresh(vid); core.retro_set_audio_sample(keep[0])
core.retro_set_audio_sample_batch(keep[1]); core.retro_set_input_poll(keep[2]); core.retro_set_input_state(inp)
core.retro_get_memory_data.restype = C.c_void_p; core.retro_load_game.argtypes = [C.c_void_p]
rom = bytearray(open(sys.argv[2], 'rb').read()); rom[6] |= 2; rom[10] = 0x90; rom = bytes(rom)
assert core.retro_load_game(C.byref(Info(sys.argv[2].encode(), rom, len(rom), None))), 'load falhou'
lab = {l.split()[2][1:]: int(l.split()[1], 16) for l in open(os.environ.get('LABELS', 'build/rua/labels.txt'))}
def mem(): return C.cast(core.retro_get_memory_data(2), C.POINTER(C.c_uint8))
def ram(n, i=0): return mem()[lab[n]+i]
def pose(): return (ram('posx', 1)+256*ram('posx', 2), ram('posy', 1)+256*ram('posy', 2), ram('angle'))
def poke(x, y, a):
    for n, i, v in (('posx', 0, 0), ('posx', 1, x & 255), ('posx', 2, x >> 8), ('posy', 0, 0), ('posy', 1, y & 255), ('posy', 2, y >> 8), ('angle', 0, a)): mem()[lab[n]+i] = v
def run(n):
    for _ in range(n): core.retro_run()
def image():
    b, w, h, pitch = shot['f']
    if fmt[0] == 1: a = np.frombuffer(b, np.uint8).reshape(h, pitch)[:, :w*4].reshape(h, w, 4)[:, :, 2::-1]
    else:
        v = np.frombuffer(b, np.uint16).reshape(h, pitch//2)[:, :w].astype(int)
        a = np.stack([(v >> 11)*255//31, (v >> 5 & 63)*255//63, (v & 31)*255//31], 2).astype(np.uint8)
    return a
