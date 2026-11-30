"""Encode ROYAL WORKSHOP (intro v3) deliverables from the rendered frames + mixed audio.

    python scripts/encode3.py

Inputs : out/final/f_0000.png … f_0269.png (1080×1920, 30 fps)
         out/audio/mix_full.wav, mix_music_only.wav (48 kHz stereo)
Outputs: out/aav-intro-v3-master.mp4   1080×1920 H.264 CRF 16 + AAC 48 kHz stereo (full mix)
         out/aav-intro-v3.mp4          720×1280 web, full mix
         out/aav-intro-v3-muted.mp4    720×1280 web, no audio track (the site's autoplay file)
         out/aav-intro-v3-music.mp4    720×1280 web, music only (sound comparison)
         out/aav-intro-v3-poster.webp  the last frame (new landing still)
         out/aav-intro-v3-storyboard.jpg, out/compare-v2-v3.jpg
"""
import os, subprocess, glob
import numpy as np
import cv2

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, '..', 'out')
FR = os.path.join(OUT, 'final', 'f_%04d.png')
AUD = os.path.join(OUT, 'audio')
V2 = os.path.join(HERE, '..', '..', 'intro-v2', 'out', 'aav-intro-v2-master.mp4')


def ff(*args):
    cmd = ['ffmpeg', '-v', 'error', '-y', *args]
    print(' '.join(cmd))
    subprocess.run(cmd, check=True)


VID = ['-c:v', 'libx264', '-preset', 'slow', '-tune', 'animation', '-pix_fmt', 'yuv420p', '-r', '30']
AAC = ['-c:a', 'aac', '-ar', '48000', '-ac', '2']


def master():
    ff('-framerate', '30', '-i', FR, '-i', os.path.join(AUD, 'mix_full.wav'), *VID, '-crf', '16', *AAC, '-b:a', '192k',
       '-shortest', '-movflags', '+faststart', os.path.join(OUT, 'aav-intro-v3-master.mp4'))


def web():
    tmp = os.path.join(OUT, '_web_video.mp4')
    ff('-framerate', '30', '-i', FR, '-vf', 'scale=720:1280:flags=lanczos', *VID, '-crf', '21', '-maxrate', '3000k',
       '-bufsize', '6000k', '-an', '-movflags', '+faststart', tmp)
    ff('-i', tmp, '-c:v', 'copy', '-an', '-movflags', '+faststart', os.path.join(OUT, 'aav-intro-v3-muted.mp4'))
    for name, wav in (('aav-intro-v3.mp4', 'mix_full.wav'), ('aav-intro-v3-music.mp4', 'mix_music_only.wav')):
        ff('-i', tmp, '-i', os.path.join(AUD, wav), '-c:v', 'copy', *AAC, '-b:a', '128k', '-shortest',
           '-movflags', '+faststart', os.path.join(OUT, name))
    os.remove(tmp)


def poster():
    last = sorted(glob.glob(os.path.join(OUT, 'final', 'f_*.png')))[-1]
    im = cv2.imread(last)
    cv2.imwrite(os.path.join(OUT, 'aav-intro-v3-poster.webp'), im, [cv2.IMWRITE_WEBP_QUALITY, 86])


BEATS = [(6, '0.2s  Royal construction'), (26, '0.9s  The slip'), (52, '1.7s  Lowering the A'),
         (79, '2.6s  It tips...'), (94, '3.1s  One paw'), (104, '3.5s  The stare'), (128, '4.3s  Annoyed'),
         (140, '4.7s  The flick'), (160, '5.3s  Winch + pin'), (180, '6.0s  Crown in flight'),
         (206, '6.9s  Landed. Cheers'), (226, '7.5s  The yawn'), (250, '8.3s  One eye closes'),
         (269, '9.0s  The royal signature')]


def label(im, text):
    bar = np.full((40, im.shape[1], 3), (26, 18, 10), np.uint8)
    cv2.putText(bar, text, (10, 27), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (120, 200, 240), 1, cv2.LINE_AA)
    return np.vstack([im, bar])


def storyboard():
    tiles = []
    for f, text in BEATS:
        im = cv2.imread(os.path.join(OUT, 'final', f'f_{f:04d}.png'))
        im = cv2.resize(im, (324, 576), interpolation=cv2.INTER_AREA)
        tiles.append(label(im, text))
    rows = [np.hstack(tiles[i:i + 7]) for i in range(0, len(tiles), 7)]
    cv2.imwrite(os.path.join(OUT, 'aav-intro-v3-storyboard.jpg'), np.vstack(rows), [cv2.IMWRITE_JPEG_QUALITY, 88])


def compare():
    """v2 (left) vs v3 (right) at matching story beats."""
    if not os.path.exists(V2):
        print('no v2 master, skip compare')
        return
    cap = cv2.VideoCapture(V2)
    pairs = [(1.2, 0.9, 'Construction'), (3.4, 3.4, 'The bear catches the A'), (6.0, 6.0, 'Crown in flight'),
             (8.97, 8.97, 'Final frame')]
    rows = []
    for t2, t3, text in pairs:
        cap.set(cv2.CAP_PROP_POS_MSEC, t2 * 1000)
        ok, a = cap.read()
        b = cv2.imread(os.path.join(OUT, 'final', f'f_{min(269, int(round(t3 * 30))):04d}.png'))
        a = cv2.resize(a, (405, 720), interpolation=cv2.INTER_AREA)
        b = cv2.resize(b, (405, 720), interpolation=cv2.INTER_AREA)
        rows.append(np.hstack([label(a, 'v2  ' + text), np.full((760, 8, 3), 20, np.uint8),
                               label(b, 'v3  ' + text)]))
    grid = np.hstack([rows[0], np.full((760, 24, 3), 20, np.uint8), rows[1]])
    grid2 = np.hstack([rows[2], np.full((760, 24, 3), 20, np.uint8), rows[3]])
    cv2.imwrite(os.path.join(OUT, 'compare-v2-v3.jpg'), np.vstack([grid, np.full((24, grid.shape[1], 3), 20, np.uint8),
                                                                   grid2]), [cv2.IMWRITE_JPEG_QUALITY, 86])


if __name__ == '__main__':
    master()
    web()
    poster()
    storyboard()
    compare()
    for n in ('aav-intro-v3-master.mp4', 'aav-intro-v3.mp4', 'aav-intro-v3-muted.mp4', 'aav-intro-v3-music.mp4',
              'aav-intro-v3-poster.webp'):
        p = os.path.join(OUT, n)
        print(f'{n}: {os.path.getsize(p) / 1e6:.2f} MB')
