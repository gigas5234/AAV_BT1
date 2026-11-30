"""Mix the ROYAL WORKSHOP soundtrack: separate stems → full mix + music-only.

    python mix.py            → ../out/audio/*.wav  (48 kHz stereo)

Loudness: integrated −17 LUFS, true peak ≤ −1 dBTP (measured with ffmpeg ebur128,
oversampled soft limiting only where needed — no heavy compression).
"""
import os, re, subprocess
import numpy as np
import engine as E
import score
import foley

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'out', 'audio')
TARGET = -17.0
TP_MAX = -1.0

# relative stem levels (LUFS of each stem before summing)
LEVELS = {'music': -20.0, 'foley_obj': -22.5, 'foley_char': -24.5, 'ambience': -35.0}


def measure(x):
    tmp = os.path.join(OUT, '_m.wav')
    E.write_wav(tmp, np.clip(x, -1, 1))
    r = subprocess.run(['ffmpeg', '-hide_banner', '-nostats', '-i', tmp, '-af', 'ebur128=peak=true', '-f', 'null', '-'],
                       capture_output=True, text=True)
    txt = r.stderr
    i = float(re.findall(r'I:\s+(-?[\d.]+) LUFS', txt)[-1])
    tp = float(re.findall(r'Peak:\s+(-?[\d.]+|-inf) dBFS', txt)[-1])
    os.remove(tmp)
    return i, tp


def gain_to(x, target):
    i, _ = measure(x / (np.abs(x).max() + 1e-12) * 0.5)
    g = 0.5 / (np.abs(x).max() + 1e-12) * 10 ** ((target - i) / 20)
    return x * g


def duck(music, events, depth_db=-3.0, attack=0.02, hold=0.12, release=0.35):
    """Dip the music a little under the big physical hits so they read."""
    n = len(music)
    g = np.ones(n)
    t = np.arange(n) / E.SR
    for t0 in events:
        a = np.clip((t - (t0 - attack)) / attack, 0, 1)
        r = np.clip(1 - (t - (t0 + hold)) / release, 0, 1)
        shape = np.where(t < t0 + hold, a, r) * (t > t0 - attack)
        g = np.minimum(g, 1 - (1 - 10 ** (depth_db / 20)) * shape)
    return music * g[:, None]


def finish(x):
    """Normalise to TARGET LUFS, then keep true peak under TP_MAX with a gentle limiter."""
    x = gain_to(x, TARGET)
    i, tp = measure(x)
    for _ in range(4):
        if tp <= TP_MAX - 0.1:
            break
        ceil = 10 ** ((TP_MAX - 0.3) / 20)
        x = E.soft_limit(x, ceil)
        x = gain_to(x, TARGET)
        i, tp = measure(x)
    return x, i, tp


def main():
    os.makedirs(OUT, exist_ok=True)
    stems = foley.build()
    stems['music'] = score.build()
    n = int(score.DUR * E.SR)
    for k in stems:
        stems[k] = stems[k][:n]
        stems[k] = gain_to(stems[k], LEVELS[k])
    hits = [foley.T_A1_STOP, foley.T_A2_LAND, foley.T_V_LAND, foley.T_FIRE + 0.13]
    music_ducked = duck(stems['music'], hits, -3.0)
    full = music_ducked + stems['foley_obj'] + stems['foley_char'] + stems['ambience']
    full = E.fft_eq(full, E.hp(30))
    full, i, tp = finish(full)
    music_only, mi, mtp = finish(stems['music'].copy())
    # stems are written at their mix level (sum ≈ the full mix before normalisation)
    for k, v in stems.items():
        E.write_wav(os.path.join(OUT, f'stem_{k}.wav'), v)
    E.write_wav(os.path.join(OUT, 'mix_full.wav'), full)
    E.write_wav(os.path.join(OUT, 'mix_music_only.wav'), music_only)
    report = {'full': (i, tp), 'music_only': (mi, mtp)}
    for k, v in stems.items():
        report['stem_' + k] = measure(v)
    with open(os.path.join(OUT, 'loudness.txt'), 'w') as fh:
        for k, (a, b) in report.items():
            line = f'{k:18s} integrated {a:6.1f} LUFS   true peak {b:6.1f} dBTP'
            print(line)
            fh.write(line + '\n')


if __name__ == '__main__':
    main()
