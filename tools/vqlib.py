"""Quantizacao vetorial com busca em C (nearest.c)."""
import ctypes, os, subprocess
import numpy as np
LIB = None
def _lib():
    here = os.path.dirname(os.path.abspath(__file__)); so = f'{here}/../build/nearest.so'
    if not os.path.exists(so):
        os.makedirs(os.path.dirname(so), exist_ok=True)
        subprocess.check_call(['gcc', '-O3', '-march=native', '-ffast-math', '-fopenmp', '-shared', '-fPIC', f'{here}/nearest.c', '-o', so])
    os.environ.setdefault('OMP_NUM_THREADS', str(max(1, (os.cpu_count() or 4)*3//4))); return ctypes.CDLL(so)
def nearest(X, C):
    global LIB; LIB = LIB or _lib()
    X, C = np.ascontiguousarray(X, np.float32), np.ascontiguousarray(C, np.float32)
    r, e = np.empty(len(X), np.int32), np.empty(len(X), np.float32); q = lambda a: a.ctypes.data_as(ctypes.c_void_p)
    LIB.nearest(q(X), len(X), q(C), len(C), X.shape[1], q(r), q(e)); return r.astype(int), e
def vq(P, feat, w, k, iters, src=False):
    """P [n, m] uint8 -> (k padroes reais representantes, indice de cada linha[, linha de origem])"""
    U, first, inv = np.unique(P, axis=0, return_index=True, return_inverse=True); inv = inv.ravel(); ww = np.bincount(inv, w).astype(np.float32)
    if len(U) <= k: return (U, inv, first) if src else (U, inv)
    X = feat(U).astype(np.float32); p = ww**.6; C = X[np.random.default_rng(7).choice(len(U), k, False, p/p.sum())]
    for it in range(iters):
        r, e = nearest(X, C); n = np.bincount(r, ww, k)
        S = np.stack([np.bincount(r, ww*X[:, j], k) for j in range(X.shape[1])], 1); ok = n > 0
        C[ok] = (S[ok]/n[ok, None]).astype(np.float32); bad = np.nonzero(~ok)[0]
        if len(bad): C[bad] = X[np.argsort(-e*ww)[:len(bad)]]
    r, d = nearest(X, C); best = np.full(k, -1)
    for i in np.lexsort((d, r))[::-1]: best[r[i]] = i
    B = best[best >= 0]; r, _ = nearest(X, X[B]); return (U[B], r[inv], first[B]) if src else (U[B], r[inv])
