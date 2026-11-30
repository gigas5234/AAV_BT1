"""Compose the design sheets + the look comparison from the rendered pieces.

    python scripts/sheets3.py
Inputs : out/sb_*.png (sheet_bear.py), out/sk_*.png (sheet_knights.py), out/kf_A|B|C.png
Outputs: out/sheet-bear.jpg, out/sheet-soldiers.jpg, out/look-ABC.jpg
"""
import os
import numpy as np
import cv2

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'out')
BG = (24, 18, 12)
INK = (150, 210, 245)
SUB = (170, 170, 170)


def rd(n):
    return cv2.imread(os.path.join(OUT, n))


def fit(im, w=None, h=None):
    if w and h:
        return cv2.resize(im, (w, h), interpolation=cv2.INTER_AREA)
    if w:
        return cv2.resize(im, (w, int(im.shape[0] * w / im.shape[1])), interpolation=cv2.INTER_AREA)
    return cv2.resize(im, (int(im.shape[1] * h / im.shape[0]), h), interpolation=cv2.INTER_AREA)


def cap(im, text, sub=None, h=46):
    bar = np.full((h, im.shape[1], 3), BG, np.uint8)
    cv2.putText(bar, text, (10, 28), cv2.FONT_HERSHEY_SIMPLEX, 0.7, INK, 2, cv2.LINE_AA)
    if sub:
        cv2.putText(bar, sub, (10 + 13 * len(text) + 12, 28), cv2.FONT_HERSHEY_SIMPLEX, 0.5, SUB, 1, cv2.LINE_AA)
    return np.vstack([im, bar])


def title(w, text, sub):
    bar = np.full((90, w, 3), BG, np.uint8)
    cv2.putText(bar, text, (24, 50), cv2.FONT_HERSHEY_SIMPLEX, 1.25, INK, 2, cv2.LINE_AA)
    cv2.putText(bar, sub, (26, 78), cv2.FONT_HERSHEY_SIMPLEX, 0.58, SUB, 1, cv2.LINE_AA)
    return bar


def hcat(ims, gap=10):
    h = max(i.shape[0] for i in ims)
    out = []
    for k, i in enumerate(ims):
        if i.shape[0] < h:
            i = np.vstack([i, np.full((h - i.shape[0], i.shape[1], 3), BG, np.uint8)])
        out.append(i)
        if k < len(ims) - 1:
            out.append(np.full((h, gap, 3), BG, np.uint8))
    return np.hstack(out)


def vcat(ims, gap=10):
    w = max(i.shape[1] for i in ims)
    out = []
    for k, i in enumerate(ims):
        if i.shape[1] < w:
            i = np.hstack([i, np.full((i.shape[0], w - i.shape[1], 3), BG, np.uint8)])
        out.append(i)
        if k < len(ims) - 1:
            out.append(np.full((gap, w, 3), BG, np.uint8))
    return np.vstack(out)


def bear():
    views = [cap(fit(rd(f'sb_{v}.png'), h=760), t) for v, t in (('front', 'Front'), ('q34', '3/4'),
                                                                   ('side', 'Side'))]
    top = hcat(views)
    ex = [('bored', '1 Bored (default)'), ('notice', '2 Notices the falling A'), ('look_down', '3 Looks down at them'),
          ('annoyed', '4 Annoyed'), ('yawn', '5 Yawn'), ('content', '6 One eye closes')]
    w = (top.shape[1] - 20) // 3
    tiles = [cap(fit(rd(f'sb_x_{k}.png'), w=w, h=w), t) for k, t in ex]
    sheet = vcat([title(top.shape[1], 'THE BEAR  -  character sheet (intro v3)',
                        'One sculpted, skinned body - shingled fur locks + painted strands - visible eyes with '
                        'lids/brows - real jaw opening - Bear Trap shackle'),
                  top, hcat(tiles[:3]), hcat(tiles[3:]), cap(fit(rd('sb_closeup.png'), w=top.shape[1] // 2),
                                                               'Fur detail')], 12)
    cv2.imwrite(os.path.join(OUT, 'sheet-bear.jpg'), sheet, [cv2.IMWRITE_JPEG_QUALITY, 88])


def soldiers():
    a = cap(fit(rd('sk_front.png'), w=1500), 'Front', 'K1 kettle hat - K2 crooked barbute + moustache + shield - '
                                                       'K3 rope-hand - Archer')
    b = cap(fit(rd('sk_q34.png'), w=1500), '3/4')
    names = {0: 'K1', 1: 'K2', 3: 'Archer'}
    rows = []
    for who in (0, 1, 3):
        tiles = [cap(fit(rd(f'sk_x{who}_{n}.png'), w=292, h=292), f'{names[who]} {n}')
                 for n in ('neutral', 'strain', 'shock', 'cheer', 'lookup')]
        rows.append(hcat(tiles))
    sheet = vcat([title(1500, 'THE SOLDIERS  -  character sheet (intro v3)',
                        'Stylised big-head knights - one skinned body (cloth, leather, boots) + matte hand-painted '
                        'armour - faces with eyes, lids, brows, mouth'), a, b] + rows, 12)
    cv2.imwrite(os.path.join(OUT, 'sheet-soldiers.jpg'), sheet, [cv2.IMWRITE_JPEG_QUALITY, 88])


def looks():
    t = {'A': 'A  Bright kingdom plaza', 'B': 'B  Lush royal workshop', 'C': 'C  Castle walls + banners (chosen)'}
    ims = [cap(fit(rd(f'kf_{v}.png'), w=540), t[v]) for v in 'ABC']
    sheet = vcat([title(1640, 'FINAL KEYFRAME  -  three environment / lighting options',
                        'Same characters and camera; only set dressing and light change. Chosen: C (raking golden '
                        'morning light, royal blue banners framing the bear).'), hcat(ims)], 12)
    cv2.imwrite(os.path.join(OUT, 'look-ABC.jpg'), sheet, [cv2.IMWRITE_JPEG_QUALITY, 88])


if __name__ == '__main__':
    bear()
    soldiers()
    looks()
    print('ok')
