"""Treino dos codigos e dos tiles contra o render exato.  Amostras: o que cada endereco de tabela deveria mostrar em milhares de cameras.
Cada volta escolhe os melhores tiles para os pares de codigos e, depois, o melhor codigo para cada endereco."""
import multiprocessing, os, time
import numpy as np
import genrua as G, treino
T0_ = time.time(); say = lambda *a: print(*a, f'{time.time()-T0_:.0f}s', flush=True); PROC = max(1, (os.cpu_count() or 4)*3//4); NPOSE = int(os.environ.get('NPOSE', 2400))
def paralelo(f, l, n=16):
    if PROC == 1: return [f(x) for x in l]
    with multiprocessing.get_context('fork').Pool(PROC) as p: return p.map(f, l, n)
def um(X):
    """tons -> contagem [n, 5*64]"""
    X = X.reshape(len(X), 64); return np.concatenate([X == k for k in range(5)], 1).astype(np.float32)
def soma(ix, n, V, w=None):
    """soma as linhas de V por grupo"""
    o = np.argsort(ix, kind='stable'); s = ix[o]; b = np.nonzero(np.diff(s, prepend=-1))[0]; out = np.zeros((n, V.shape[1]), np.float32)
    if len(s): out[s[b]] = np.add.reduceat(V[o]*(w[o, None] if w is not None else 1), b, 0)
    return out
def modo(H): return H.reshape(-1, 5, 64).argmax(1).astype(np.uint8)
class Proj:
    """projecao das caracteristicas de um tile em poucas dimensoes"""
    def __init__(s, X, w, d, cru): s.cru = cru; F = G.feat(X, cru); s.B, v = treino.pca(F, w, d); say('  projecao', d, 'dimensoes guarda %.1f%%' % (100*v))
    def __call__(s, X): X = X.reshape(len(X), 64); return np.concatenate([G.feat(X[i:i+40000], s.cru) @ s.B for i in range(0, len(X), 40000)])
def _amostra(l):
    import exato, linhas
    up, lo, ch = [], [], []; C = G.colunas(l)
    for n, p in enumerate(l):
        t, pal, h, chao = exato.cena(*p, True); B = t.reshape(30, 8, 32, 8).transpose(0, 2, 1, 3).astype(np.uint8); FB = chao.reshape(15, 8, 32, 8).transpose(0, 2, 1, 3).astype(np.uint8); c = {k: v[n] for k, v in C.items()}; coln = np.zeros(32, int)
        for x in range(32):
            if c['ceu'][x]: continue
            nl, nu = CNL[c['s'][x], c['hl'][x]], CNU[c['var'][x], c['s'][x], c['L'][x]]; coln[x] = nl; k = [c[q][x] for q in ('s', 'hl', 'L', 'var', 'd', 'u', 'cut')]
            for t_ in range(nl): lo.append((k+[t_], B[15+t_, x]))
            for t_ in range(nu): up.append((k+[t_], B[14-t_, x]))
        for (t_, x), q in linhas.chao(*p, coln).items():
            if q[0] != 'S' and q[0] != 'R': ch.append((q, FB[t_, x]))
    return np.array([k for k, _ in up], np.int32), np.array([b for _, b in up], np.uint8).reshape(-1, 64), np.array([k for k, _ in lo], np.int32), np.array([b for _, b in lo], np.uint8).reshape(-1, 64), ch
def tabelas_n():
    """linhas de tiles que cada altura e inclinacao ocupam embaixo e em cima"""
    global CNL, CNU
    s, h, t = [m.ravel() for m in np.meshgrid(np.arange(24), np.arange(256), np.arange(15), indexing='ij')]; Lb = np.log(np.maximum(G.HB, .1)/G.HMN)/G.LSTEP; ok = (G.vlow(Lb[h], G.SV[s], t, True) != 7).any((1, 2)); CNL = ok.reshape(24, 256, 15).sum(2)
    v, s, h, t = [m.ravel() for m in np.meshgrid(np.arange(2), np.arange(24), np.arange(256), np.arange(15), indexing='ij')]; CNU = (G.vup(h.astype(float), G.SV[s], t, v, True) != 8).any((1, 2)).reshape(2, 24, 256, 15).sum(3)
def parede(nome, up, K, X, nV, nt, voltas):
    """K: s, hl, L, var, d, u, cut, linha.  -> codigos V por endereco, codigos U por endereco, tiles, tabela de pares"""
    g = np.random.default_rng(2); s, hl, L, var, d, u, cut, t = K.T; nvar = 2 if up else 1; CN = CNU if up else CNL[None]; H = L if up else hl; nl = G.NUU if up else 1; UL = G.ULIST if up else np.zeros(24, int); NUa = nl*G.ND*256; Lb = np.log(G.HB/G.HMN)/G.LSTEP; lev = np.arange(256.) if up else Lb
    pat = (lambda v_, s_, h_, t_: G.vup(lev[h_], G.SV[s_], t_, v_, True)) if up else (lambda v_, s_, h_, t_: G.vlow(lev[h_], G.SV[s_], t_, True)); vv = var if up else 0*var
    # todo endereco V ganha tambem amostras inventadas, para nenhum ficar sem treino
    A_ = np.stack([m.ravel() for m in np.meshgrid(np.arange(nvar), np.arange(24), np.arange(256), np.arange(15), indexing='ij')], 1); A_ = A_[A_[:, 3] < CN[A_[:, 0], A_[:, 1], A_[:, 2]]]; A_ = np.repeat(A_, 2, 0); th = abs(G.SV[A_[:, 1]])/120*G.F
    dd = G.HZ/np.maximum(G.hL(lev[A_[:, 2]]), 1)/G.F*np.sqrt(1+th*th); da = abs(np.log(dd)[:, None]-np.log(G.DVAL)[None]).argmin(1); ua = g.integers(0, 256, len(A_)); XA = G.wcompose(pat(*A_.T), G.umask(da, ua), up).reshape(-1, 64)
    n0 = len(K); X = np.concatenate([X, XA]); s, H, vv, t, d, u, cut = (np.concatenate([a, b]) for a, b in zip((s, H, vv, t, d, u, cut), (A_[:, 1], A_[:, 2], A_[:, 0], A_[:, 3], da, ua, 0*ua))); w = np.ones(len(X), np.float32); w[n0:] = .06
    if not up: base = (X.reshape(-1, 8, 8)[:, 7] == 4).mean(1) > .5; w[:n0][base[:n0]] *= 2.5                 # a base do predio, contra a calcada: linha que tem de sair reta
    q = G.SETS[s]; va = ((vv*24+s)*256+H)*15+t; NA = nvar*24*256*15; ua = (UL[s]*G.ND+d)*256+u; livre = cut == 0; sub = g.choice(len(X), min(50000, len(X)), False); pr = Proj(X[sub], w[sub], 40, .6); F = pr(X); say(nome, n0, 'amostras reais,', len(X)-n0, 'inventadas')
    # semente: V agrupado pelo desenho das faixas, U pelo das colunas
    AV = np.stack([m.ravel() for m in np.meshgrid(np.arange(nvar), np.arange(24), np.arange(256), np.arange(15), indexing='ij')], 1); cv = np.zeros(NA, int); hist = np.bincount(va, w, NA)+.05; VR = np.zeros((G.NSET, nV, 8, 8), np.uint8)
    for k in range(G.NSET):
        i = np.nonzero((G.SETS[AV[:, 1]] == k) & (AV[:, 3] < CN[AV[:, 0], AV[:, 1], AV[:, 2]]))[0]; M = pat(*AV[i].T); f = np.concatenate([G.vfeat(M[j:j+20000]) for j in range(0, len(M), 20000)]); B, _ = treino.pca(f, hist[i], 32); f = f @ B; r, e, _ = treino.kmeans(f, hist[i]**.75, nV, 20); cv[i] = r
        for j in range(nV): m = np.nonzero(r == j)[0]; VR[k, j] = M[m[e[m].argmin()]] if len(m) else 0
    DDc, UU = [m.ravel() for m in np.meshgrid(np.arange(G.ND), np.arange(256), indexing='ij')]; MU = G.umask(DDc, UU); fu = G.ufeat(MU).reshape(len(MU), -1); m_ = np.zeros(fu.shape[1], bool); m_[:8 if up else 0] = True; m_[8:16] |= not up; m_[16:] = True; fu = fu[:, m_]; cu = np.zeros(NUa, int); NF = G.NU-G.NCUT; UR = np.zeros((nl, G.NU, 3, 8), np.uint8); UR[:, NF:] = G.CUTS; hu = np.bincount(ua[livre], w[livre], NUa)+.02
    for k in range(nl):
        r, e, _ = treino.kmeans(fu, hu[k*8192:(k+1)*8192]**.75, NF, 25); cu[k*8192:(k+1)*8192] = r
        for j in range(NF): m = np.nonzero(r == j)[0]; UR[k, j] = MU[m[e[m].argmin()]] if len(m) else MU[0]
    NP = G.NSET*nV*G.NU; ps, pv, pu = [m.ravel() for m in np.meshgrid(np.arange(G.NSET), np.arange(nV), np.arange(G.NU), indexing='ij')]; PRI = np.concatenate([G.wcompose(VR[ps[j:j+20000], pv[j:j+20000]], UR[G.ULIST[ps[j:j+20000]*3] if up else 0*ps[j:j+20000], pu[j:j+20000]], up) for j in range(0, NP, 20000)]).reshape(-1, 64); FP = pr(PRI); HP = um(PRI)
    ov = np.argsort(va, kind='stable'); iv = np.searchsorted(va[ov], np.arange(NA+1)); lu = np.nonzero(livre)[0]; ou = lu[np.argsort(ua[lu], kind='stable')]; iu = np.searchsorted(ua[ou], np.arange(NUa+1)); C = None; ONE = None
    for volta in range(voltas+1):
        uc = np.where(livre, cu[ua], NF+cut-1); par = (q*nV+cv[va])*G.NU+uc; W = np.bincount(par, w, NP); EPS = .03; FM = (soma(par, NP, F, w)+EPS*FP)/(W+EPS)[:, None]; r, e, C = treino.kmeans(FM, W+EPS, nt, 12 if C is None else 5, C=C)
        H1 = np.zeros((nt, 320), np.float32)
        for j in range(0, len(X), 200000): H1 += soma(r[par[j:j+200000]], nt, um(X[j:j+200000]), w[j:j+200000])
        TL = modo(H1+EPS*soma(r, nt, HP)); gt = pr(TL); er = (w[:n0]*((F[:n0]-gt[r[par[:n0]]])**2).sum(1)).sum()/w[:n0].sum(); dif = (TL[r[par[:n0]]] != X[:n0]).mean(); say(f'  {nome} volta {volta}: erro {er:.3f}, pixels diferentes {100*dif:.2f}%')
        if volta == voltas: break
        cv = treino.escolhe(F[ov], w[ov], iv, r, ((q*nV)*G.NU+uc)[ov], G.NU, nV, gt, cv); cu = treino.escolhe(F[ou], w[ou], iu, r, ((q*nV+cv[va])*G.NU)[ou], 1, NF, gt, cu)
    return cv.reshape(nvar, 24, 256, 15), cu.reshape(nl, G.ND, 256), TL.reshape(-1, 8, 8), r.reshape(G.NSET, nV, G.NU)
T3 = np.array([4, 4, 4, 3, 2, 4, 4, 4], np.uint8)          # zona de um eixo sozinho -> tom
def junta(A, B): ra, rb = A != 4, B != 4; T = np.where(ra | rb, 3, 4); T = np.where((A == 2) & ~rb, 2, T); return np.where((B == 2) & ~ra, 2, T).astype(np.uint8)
def _longe(p):
    import exato
    h = int(G.sector(p[2])); ax = ((p[0], p[2]), (p[1], (p[2]-64) & 255)); A, Z = [], []
    for l, (cam, i) in enumerate((ax[h], ax[1-h])):
        P = (G.P0[:, i, None]+G.DP[:, i, None]*np.arange(32)+(cam << 7)) & 0xffffff; A.append((((np.array(G.GROUPS)[:, None]*2+l)*3+G.TYP[P >> 16])*G.NCLASS+CLS[:, :, i])*256+(P >> 8 & 255)); Z.append(T3[exato.eixo(cam, i)[:32].reshape(4, 8, 32, 8).transpose(0, 2, 1, 3) & 7])
    return np.array(A), np.array(Z)
def longe(ps):
    """linhas 0-3: classes de inclinacao e codigos por eixo -> cls, code, desenho de cada codigo, contagem por par"""
    global CLS
    CLS = np.zeros((4, 32, 256), int)
    for gi in range(G.NG):
        rw = [t for t in range(4) if G.GROUPS[t] == gi]
        for h in range(2):
            am = np.nonzero((G.sector(G.A256) == h) & (G.A256 % 2 == 0))[0]; tt, aa = np.meshgrid(np.arange(32), am, indexing='ij'); g = np.concatenate([np.stack([x.ravel(), y.ravel()], 1) for _, x, y in (G.fgeom(t, tt, aa+.5) for t in rw)]); m = np.hypot(*g.T); r, _, _ = treino.kmeans(np.concatenate([g/m[:, None], .6*np.log(m)[:, None]], 1), np.ones(len(g)), G.NCLASS, 40); r = r.reshape(len(rw), 32, -1)
            for i, t in enumerate(rw): CLS[t][:, am] = CLS[t][:, am+1] = r[i]
    S = paralelo(_longe, ps); A = np.stack([s[0] for s in S]); Z = np.stack([s[1] for s in S]); NA = G.NG*2*3*G.NCLASS*256; ix = A.ravel(); H = soma(ix, NA, um(Z.reshape(-1, 64))); n = np.bincount(ix, minlength=NA); code = np.zeros(NA, int); rep = np.full((G.NG, 2, 128, 8, 8), 4, np.uint8); BR = G.EMB[:, 0]
    for gi in range(G.NG):
        for l in range(2):
            i0 = (gi*2+l)*3*G.NCLASS*256; sl = slice(i0, i0+3*G.NCLASS*256); k = np.nonzero(n[sl])[0]; h = H[sl][k]/n[sl][k, None]; z = h.reshape(-1, 5, 8, 8); y = np.tensordot(z, BR, (1, 0)).astype(np.float32); c = z[:, 2]; f = np.concatenate([G.blur(y).reshape(len(k), -1), .6*y.reshape(len(k), -1), .5*G.blur(c).reshape(len(k), -1), .3*c.reshape(len(k), -1)], 1); w = n[sl][k]**.75; B, _ = treino.pca(f, w, 28); r, _, _ = treino.kmeans(f @ B, w, G.NCODE[l], 30); rep[gi, l, :r.max()+1] = modo(soma(r, r.max()+1, H[sl][k])).reshape(-1, 8, 8)
            C = np.full(3*G.NCLASS*256, -1); C[k] = r; C = C.reshape(-1, 256)
            for q in C:
                v = np.nonzero(q >= 0)[0]; q[:] = q[v[abs(np.arange(256)[:, None]-v[None]).argmin(1)]] if len(v) else r[0]
            code[sl] = C.ravel()
    ca = code[A]; g_ = np.broadcast_to(np.array(G.GROUPS)[None, :, None], ca[:, 0].shape); par = ((g_*128+ca[:, 0])*128+ca[:, 1]).ravel(); T = junta(Z[:, 0], Z[:, 1]).reshape(-1, 64); HP = soma(par, G.NG*128*128, um(T)); return CLS, code.reshape(G.NG, 2, 3, G.NCLASS, 256), rep, HP
def chao(ps, CH):
    """todos os tiles de chao: meio-fio, faixa, quinas e linhas 0-3 -> tiles e tabelas de numeros"""
    import linhas as N
    cls, code, rep, HP = longe(G.poses_jogo(int(os.environ.get("NLONGE", 4000)), 77)); say('chao de longe'); P, W, fim = [np.full((8, 8), 4, np.uint8), np.full((8, 8), 3, np.uint8)], [1e6, 1e6], {}; P = [np.array(P)]; W = [np.array(W)]; at = 2
    kb, kx = np.zeros(N.TC.shape), np.zeros(N.FXV.shape); HQ = np.zeros((128, 128, 320), np.float32)
    for k, X in CH:
        if k[0] == 1: kb[k[1:]] += 1
        elif k[0] == 2: kx[k[1:]] += 1
        elif k[1] and k[2]: HQ[k[1], k[2]] += um(X.reshape(1, 64))[0]
    ib, ix = np.argwhere(N.TC != 0), np.argwhere(N.FXV); P += [N.BORDA[tuple(ib.T)], N.FAIXA[tuple(ix.T)]]; W += [kb[tuple(ib.T)]+.15, kx[tuple(ix.T)]*1.5+.05]
    q = np.arange(128); R = N.BORDA[q >> 6, q >> 5 & 1, (q >> 3 & 3)*8+3, (q & 7)*8+4]; a, b = [m.ravel() for m in np.meshgrid(q, q, indexing='ij')]; pr = np.where((R[a] == 4) & (R[b] == 4), 4, 3).astype(np.uint8); H = HQ.reshape(-1, 320); n = H.sum(1)/64; P.append(modo(H+.3*um(pr)).reshape(-1, 8, 8)); W.append(n+.004)
    gg, a, b = [m.ravel() for m in np.meshgrid(np.arange(G.NG), np.arange(128), np.arange(128), indexing='ij')]; ok = a < G.NCODE[0]; pr = junta(rep[gg, 0, a], rep[gg, 1, b]); n = HP.sum(1)/64; P.append(modo(HP+.2*um(pr)).reshape(-1, 8, 8)); W.append(np.where(ok, .35*n+.003, 0))
    n_ = [len(x) for x in P]; P, W = np.concatenate(P), np.concatenate(W).astype(np.float32); U, inv = np.unique(P.reshape(-1, 64), axis=0, return_inverse=True); inv = inv.ravel(); w = np.bincount(inv, W); say('chao:', len(P), 'pedidos,', len(U), 'desenhos diferentes')
    PRJ = Proj(U, w.astype(np.float32), 48, 1.2); f = PRJ(U); fx = [inv[0], inv[1]]; k = G.NTFLOOR-2; ord_ = np.argsort(-w); ord_ = ord_[~np.isin(ord_, fx)]; r, e, C = treino.kmeans(f, w**.9, k, 25, C=f[ord_[:k]]); TL = np.zeros((k, 64), np.uint8); best = np.full(k, np.inf)
    # cada tile e' um desenho de verdade (nao a media): o mais perto do centro do grupo
    d = ((f-C[r])**2).sum(1); o = np.lexsort((d, r)); f1 = np.nonzero(np.diff(r[o], prepend=-1))[0]; TL[r[o[f1]]] = U[o[f1]]; r, e = G.nearest(f, PRJ(TL)); num = r+2; num[fx[0]], num[fx[1]] = 0, 1; T = np.concatenate([[np.full(64, 4)], [np.full(64, 3)], TL]).astype(np.uint8); num = num[inv]; say('chao:', len(T), 'tiles; pixels trocados %.2f%%' % (100*np.average((T[num] != P.reshape(-1, 64)).mean(1)[2:], weights=W[2:])))
    c = np.cumsum([0]+n_); tb = np.full(N.TC.shape, -1); tb[tuple(ib.T)] = num[c[1]:c[2]]; tx = np.full(N.FXV.shape, -1); tx[tuple(ix.T)] = num[c[2]:c[3]]; tq = num[c[3]:c[4]].reshape(128, 128).copy(); tq[0] = tq[:, 0] = -1
    return dict(cls=cls, code=code, pf=num[c[4]:c[5]].reshape(G.NG, 128, 128)[:, :G.NCODE[0]], tf=T.reshape(-1, 8, 8), tb=tb, tx=tx, tq=tq)
def build(cache):
    if os.path.exists(cache): return dict(np.load(cache))
    tabelas_n(); ps = G.poses_jogo(NPOSE); S = paralelo(_amostra, [ps[i:i+20] for i in range(0, NPOSE, 20)], 1); KU, XU, KL, XL = (np.concatenate([s[i] for s in S]) for i in range(4)); CH = [c for s in S for c in s[4]]; say('amostras', len(KU), len(KL), len(CH)); del S; o = {}; V = int(os.environ.get('VOLTAS', 6))
    o.update(chao(ps, CH)); cv, cu, o['wu'], o['pu'] = parede('cima', True, KU, XU, G.NVU, G.NTUP, V); o['uu'] = cu; o['vu'] = np.concatenate([cv, CNU[..., None]], 3)
    cv, cu, o['wl'], o['pl'] = parede('baixo', False, KL, XL, G.NVL, G.NTLOW, V); o['ul'] = cu[0]; o['vl'] = np.concatenate([cv[0], CNL[..., None]], 2); np.savez_compressed(cache, **o); return o
