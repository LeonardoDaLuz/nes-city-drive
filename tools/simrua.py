"""Mostra o cenario no PC, com os mesmos tiles da ROM.  uso: simrua.py saida.png build/rua/vq.npz"""
import sys, numpy as np, genrua as G; from PIL import Image
P2C02 = """626262 001c95 1904ac 42009d 61006b 6e0025 650500 491e00 223700 004900 004f00 004816 00355e 000000 000000 000000
ababab 0c4edb 3d2eff 7115f3 9b0bb9 b01262 a92704 894600 576600 237f00 008900 008332 006d90 000000 000000 000000
ffffff 57a5ff 8287ff b46dff df60ff f863c6 f8746d de9020 b3ae00 81c800 56d522 3dd36f 3ec1c8 4e4e4e 000000 000000
ffffff bee0ff cdd4ff e0caff f1c4ff fcc4ef fdcace f5d4af e6df9c d3e99a c2efa8 b7efc4 b6eae5 b8b8b8 000000 000000""".split(); RGB = np.array([[int(h[i:i+2], 16) for i in (0, 2, 4)] for h in P2C02], np.uint8)
if __name__ == '__main__':
    o = G.build(sys.argv[2]); V = [(16, 28.5, 192), (16.5, 24.5, 192), (15.5, 20, 200), (14.5, 17.5, 224), (16, 16, 20), (6, 16, 0), (26, 26, 160), (6.5, 6, 32), (16, 6.5, 100)]
    im = [np.pad(RGB[G.render(o, int(x*256), int(y*256), a)], ((3, 3), (3, 3), (0, 0))) for x, y, a in V]; Image.fromarray(np.vstack([np.hstack(im[i:i+3]) for i in (0, 3, 6)])).resize((262*6, 246*6), 0).save(sys.argv[1])
