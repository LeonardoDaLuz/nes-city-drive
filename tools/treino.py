"""Ferramentas do treino dos tiles contra o render exato (treino.c)."""
import ctypes, os, subprocess
import numpy as np
LIB = None; P_ = lambda a: a.ctypes.data_as(ctypes.c_void_p)
def lib():
    global LIB
    if LIB is None:
        here = os.path.dirname(os.path.abspath(__file__)); so = f'{here}/../build/treino.so'; src = f'{here}/treino.c'
        if not os.path.exists(so) or os.path.getmtime(so) < os.path.getmtime(src):
            os.makedirs(os.path.dirname(so), exist_ok=True); tmp = f'{so}.{os.getpid()}'; subprocess.check_call(['gcc', '-O3', '-march=native', '-ffast-math', '-fopenmp', '-shared', '-fPIC', src, '-o', tmp]); os.replace(tmp, so)
        LIB = ctypes.CDLL(so)
    return LIB
f32 = lambda a: np.ascontiguousarray(a, np.float32); i32 = lambda a: np.ascontiguousarray(a, np.int32)
def kmeans(X, w, k, iters=25, seed=1, C=None):
    """-> grupo de cada linha, erro, centros"""
    X, w = f32(X), f32(w); n, d = X.shape; k = min(k, n)
    if C is None: p = w.astype(float)**.75+1e-12; C = X[np.random.default_rng(seed).choice(n, k, False, p/p.sum())].copy()
    C = f32(C).copy(); r, e = np.zeros(n, np.int32), np.zeros(n, np.float32); lib().kmeans(P_(X), P_(w), n, d, P_(C), k, iters, P_(r), P_(e)); return r.astype(int), e, C
def escolhe(F, w, ini, tab, base, passo, nc, g, cod):
    F, w, ini, tab, base, g = f32(F), f32(w), i32(ini), i32(tab), i32(base), f32(g); cod = i32(cod).copy(); lib().escolhe(P_(F), P_(w), P_(ini), len(ini)-1, P_(tab), P_(base), passo, nc, P_(g), F.shape[1], P_(cod)); return cod.astype(int)
def pca(F, w, d):
    """base ortogonal dos d eixos de maior variancia (sem tirar a media: projecao linear)"""
    G = (F*w[:, None]).T.astype(np.float64) @ F; v, Q = np.linalg.eigh(G); return Q[:, ::-1][:, :d].astype(np.float32), v[::-1][:d].sum()/v.sum()
