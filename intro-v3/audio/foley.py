"""ROYAL WORKSHOP — Foley + ambience, synced to the animation contact frames.

Characters: leather boots on stone, armour jingle, the bear's soft heavy steps and
fur, claps, the low natural yawn.  Objects: gold letters scraping/landing on stone,
rope creak, catapult (winch ratchet, wood strain, pin, release thwack), the crown's
air, its clear-but-soft landing, the plaque dropping into its hook.
Ambience: a light courtyard wind, cloth banners, a far bird.
"""
import math
import numpy as np
import engine as E
from engine import SR, Track, noise, env_ad, fft_eq, lp, hp, bp

DUR = 9.0
rng = np.random.default_rng(1974)
T_SLIP, T_A1_STOP, T_A2_LAND = 0.82, 1.5, 2.45
T_TIP0, T_CATCH, T_FREEZE0, T_FREEZE1 = 2.62, 3.12, 3.22, 3.66
T_UP0, T_UP1, T_ANNOY, T_FLICK, T_V_LAND = 3.7, 3.98, 4.05, 4.42, 4.78
T_CRANK0, T_CRANK1, T_PIN, T_FIRE, T_LAUNCH, T_LAND = 4.15, 5.2, 5.42, 5.47, 5.6, 6.66
T_CHEER, T_YAWN0, T_YAWN1 = 6.8, 7.15, 7.85
T_BEAR0 = 1.95


def P(n):
    return E.read_wav(E.os.path.join(E.SAMPLES, 'Percussion__' + n))


def mono(x):
    return x.mean(1) if x.ndim == 2 else x


def pitch(x, semis):
    return E.resample(x if x.ndim == 2 else np.stack([x, x], 1), 2 ** (semis / 12))


def filt(x, *fns):
    x2 = x if x.ndim == 2 else x[:, None]
    for fn in fns:
        x2 = fft_eq(x2, fn)
    return x2 if x.ndim == 2 else x2[:, 0]


# ── voices ─────────────────────────────────────────────────────────────────────
def boot_step(v=1.0, size=1.0):
    """Small leather boot on stone: a soft heel knock + a gritty scuff."""
    n = int(0.12 * SR)
    t = np.arange(n) / SR
    f0 = rng.uniform(140, 220) / size
    knock = np.sin(2 * np.pi * f0 * t) * np.exp(-t / 0.018)
    scuff = filt(noise(0.12, rng.integers(1e9)), bp(rng.uniform(2200, 3800), 1.2)) * env_ad(n, 0.002, 0.016)
    grit = filt(noise(0.12, rng.integers(1e9)), hp(5000)) * env_ad(n, 0.004, 0.03) * 0.25
    return (knock * 0.55 + scuff * 0.8 + grit) * v


def jingle(v=1.0):
    """Armour plates and mail: a few short inharmonic metal ticks."""
    n = int(0.16 * SR)
    t = np.arange(n) / SR
    out = np.zeros(n)
    for k in range(rng.integers(2, 5)):
        d = int(rng.uniform(0, 0.05) * SR)
        f = rng.uniform(2600, 7200)
        e = np.exp(-np.maximum(t - d / SR, 0) / rng.uniform(0.012, 0.03)) * (t >= d / SR)
        out += np.sin(2 * np.pi * f * t + rng.uniform(0, 6)) * e * rng.uniform(0.3, 1.0)
    return out * v * 0.25


def metal_thud(v=1.0, semis=-12, lp_hz=1800, body=1.0):
    a = pitch(P('Anvil_Hit1_v1_Sum.wav'), semis)
    a = filt(a, lp(lp_hz, 2))
    k = filt(P('BDrumNewhit_v2_rr1_Sum.wav'), lp(400))
    n = max(len(a), len(k))
    out = np.zeros((n, 2))
    out[:len(a)] += a * 0.6
    out[:len(k)] += k * 0.8 * body
    return out * v


def scrape(dur, v=1.0, surges=()):
    """Metal letter base dragged over stone: resonant noise + low rumble, pulsing with the shoves."""
    n = int(dur * SR)
    t = np.arange(n) / SR
    x = noise(dur, 5)
    a = filt(x, bp(1400, 3)) * 0.6 + filt(x, bp(3100, 5)) * 0.35 + filt(noise(dur, 6), lp(220)) * 1.2
    amp = np.full(n, 0.25)
    for t0, t1 in surges:
        amp += np.clip(np.sin(np.pi * np.clip((t - t0) / (t1 - t0), 0, 1)), 0, 1)
    jitter = 1 + 0.35 * np.sin(2 * np.pi * 23 * t) * np.sin(2 * np.pi * 3.1 * t)
    return a * amp * jitter * v


def rope_creak(dur, v=1.0, rate=9.0):
    """Rope under load: a train of tiny frictional clicks with a woody resonance."""
    n = int(dur * SR)
    out = np.zeros(n)
    t = 0.0
    while t < dur:
        i = int(t * SR)
        m = min(n - i, int(0.02 * SR))
        out[i:i + m] += rng.uniform(0.4, 1.0) * np.exp(-np.arange(m) / (0.0015 * SR))
        t += rng.exponential(1 / rate)
    out = filt(out, bp(900, 4)) * 2.0 + filt(out, bp(2300, 6))
    return out * v


def wood_creak(dur, v=1.0, f0=95):
    """Timber under strain: a slow stick-slip with a woody formant."""
    n = int(dur * SR)
    t = np.arange(n) / SR
    f = f0 * (1 + 0.15 * np.sin(2 * np.pi * 1.3 * t)) + 8 * np.cumsum(rng.standard_normal(n)) / SR
    saw = ((np.cumsum(f) / SR) % 1.0) * 2 - 1
    y = filt(saw, bp(650, 3)) * 0.8 + filt(saw, bp(1500, 5)) * 0.4
    e = np.sin(np.pi * np.clip(t / dur, 0, 1)) ** 0.7
    g = guiro = mono(pitch(P('Guiro-Slow_v1_Sum.wav'), -9))
    g = filt(g, lp(1800))[:n]
    yy = y * e * 0.5
    yy[:len(g)] += g[:n] * 0.6 * e[:len(g)]
    return yy * v


def whoosh(dur, f0=300, f1=1400, v=1.0, q=1.3, seed=None):
    n = int(dur * SR)
    x = noise(dur, seed)
    seg = 1024
    out = np.zeros(n)
    for i in range(0, n, seg):
        fc = f0 + (f1 - f0) * (i / n)
        out[i:i + seg] = filt(x[i:i + seg], bp(fc, q))[: min(seg, n - i)]
    e = np.sin(np.pi * np.arange(n) / n) ** 1.6
    return out * e * v * 2.0


def soft_thud(v=1.0, f0=55, dur=0.35):
    n = int(dur * SR)
    t = np.arange(n) / SR
    f = f0 * (1 + 0.6 * np.exp(-t / 0.03))
    body = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.08)
    fur = filt(noise(dur, rng.integers(1e9)), bp(700, 0.8)) * env_ad(n, 0.005, 0.05) * 0.35
    return (body + fur) * v


def fur_swish(dur, v=1.0):
    n = int(dur * SR)
    return filt(noise(dur, rng.integers(1e9)), bp(1100, 0.7), lp(3500)) * np.sin(np.pi * np.arange(n) / n) ** 2 * v


def chime_soft(v=1.0):
    """Clear but not sharp: low-passed glock + bowl-like partials."""
    g = E.Inst('*Glock*').note(84, 1.2, 1.0)
    g = filt(g, lp(5200, 2))
    n = int(1.6 * SR)
    t = np.arange(n) / SR
    bowl = sum(a * np.sin(2 * np.pi * f * t) * np.exp(-t / d) for f, a, d in
               ((523.3, 1.0, 0.45), (1290, 0.35, 0.3), (2210, 0.15, 0.2)))
    bowl *= np.clip((1.6 - t) / 0.4, 0, 1) ** 2          # fade, no truncation click
    out = np.zeros((max(len(g), n), 2))
    out[:len(g)] += g * 0.55
    out[:n] += np.stack([bowl, bowl], 1) * 0.12
    return out * v


def clap(v=1.0):
    n = int(0.09 * SR)
    x = noise(0.09, rng.integers(1e9))
    e = np.zeros(n)
    for d in (0, 0.006, 0.013):
        k = int(d * SR)
        e[k:] += np.exp(-np.arange(n - k) / (0.007 * SR))
    return filt(x * e, bp(1500, 1.1)) * v * 0.9


def yawn(dur, v=1.0, f_hi=118, f_lo=72):
    """A big, low, natural yawn: breath in → voiced 'haaaa' (falling pitch, formants
    closing from 'ah' to 'mm') → breath out."""
    n = int(dur * SR)
    t = np.arange(n) / SR
    u = t / dur
    voiced = np.clip((u - 0.18) / 0.12, 0, 1) * np.clip((0.86 - u) / 0.14, 0, 1)
    f = f_hi + (f_lo - f_hi) * np.clip((u - 0.2) / 0.65, 0, 1) ** 0.8
    f *= 1 + 0.012 * np.sin(2 * np.pi * 5.2 * t) + 0.004 * rng.standard_normal(n).cumsum() / np.sqrt(n)
    ph = np.cumsum(f) / SR
    # glottal-ish pulse: smoothed saw with soft rolloff
    src = ((ph % 1.0) * 2 - 1) - 0.9 * np.sin(2 * np.pi * ph)
    breath = noise(dur, 77)
    out = np.zeros(n)
    hop = 1024
    for i in range(0, n, hop):
        uu = u[i]
        op = np.clip((uu - 0.15) / 0.3, 0, 1) * np.clip((0.9 - uu) / 0.3, 0, 1)   # mouth openness
        F1 = 300 + 450 * op
        F2 = 850 + 350 * op
        F3 = 2400
        seg_ = src[i:i + hop] * voiced[i:i + hop] + breath[i:i + hop] * (0.18 + 0.25 * (1 - voiced[i:i + hop]))
        y = (filt(seg_, bp(F1, 3.0)) * 1.0 + filt(seg_, bp(F2, 4.0)) * 0.5 + filt(seg_, bp(F3, 6.0)) * 0.12)
        out[i:i + hop] = y[:len(out[i:i + hop])]
    out = filt(out, lp(3200), hp(60))
    env = np.clip(u / 0.12, 0, 1) * np.clip((1 - u) / 0.18, 0, 1)
    return out * env * v


# ── build the stems ────────────────────────────────────────────────────────────
def build():
    ch = Track(DUR + 2)     # characters
    ob = Track(DUR + 2)     # objects
    am = Track(DUR + 2)     # ambience

    # knights pushing (0 → 1.5): quick little steps, armour jingles, the slip
    t = 0.05
    k = 0
    while t < T_A1_STOP + 0.1:
        if abs(t - T_SLIP) > 0.08:
            ch.add(boot_step(0.5 + 0.2 * rng.uniform(), 0.9), t, 0.55, -0.35 + 0.1 * (k % 2))
            if k % 3 == 0:
                ch.add(jingle(0.7), t + 0.01, 0.6, -0.3)
        t += rng.uniform(0.13, 0.17)
        k += 1
    ch.add(filt(noise(0.25, 3), bp(2800, 0.8)) * env_ad(int(0.25 * SR), 0.01, 0.07) * 0.6, T_SLIP, 0.6, -0.3)
    ch.add(jingle(1.2), T_SLIP + 0.05, 0.7, -0.3)
    ob.add(scrape(T_A1_STOP + 0.05, 0.55, surges=((0.0, 0.42), (0.62, 1.18), (1.18, 1.5))), 0.0, 0.5, -0.35)
    ob.add(metal_thud(0.9, -10, 1600), T_A1_STOP, 0.75, -0.35)
    ob.add(filt(pitch(P('Anvil_Hit1_v1_Sum.wav'), 7), lp(4500)) * 0.25, T_A1_STOP + 0.08, 0.5, -0.35)  # helmet bonk
    # walking aside
    for i in range(5):
        ch.add(boot_step(0.4), 1.55 + i * 0.09, 0.45, -0.2)
    # rope lowering A2 (0.9 → 2.45)
    ob.add(rope_creak(1.5, 0.35, 11), 0.95, 0.5, 0.25)
    ch.add(filt(noise(0.9, 9), bp(2400, 1.0)) * 0.08 * np.sin(np.linspace(0, np.pi, int(0.9 * SR))) ** 2, 1.0, 0.5, 0.35)  # boots skid
    # A2 lands; K3 falls on his bottom; the rope zips up
    ob.add(metal_thud(1.0, -13, 1400, 1.2), T_A2_LAND, 0.95, 0.0)
    ob.add(filt(noise(0.4, 11), hp(3000)) * env_ad(int(0.4 * SR), 0.003, 0.08) * 0.12, T_A2_LAND + 0.01, 0.6, 0.0)
    ch.add(soft_thud(0.5, 90, 0.25), T_A2_LAND + 0.16, 0.5, 0.35)
    ch.add(jingle(1.0), T_A2_LAND + 0.17, 0.5, 0.35)
    ob.add(whoosh(0.28, 900, 2800, 0.25, 2.0, 4), T_A2_LAND + 0.05, 0.4, 0.1)

    # tipping: metal groan + knights' scramble
    ob.add(wood_creak(0.5, 0.2, 70), T_TIP0, 0.35, -0.1)
    for i in range(6):
        ch.add(boot_step(0.35), T_TIP0 + 0.05 + i * 0.07, 0.4, -0.25)
    ch.add(jingle(1.0), T_TIP0 + 0.12, 0.55, -0.25)
    # the bear's heavy, soft footsteps (+ fur)
    for i in range(3):
        ft = T_BEAR0 + 0.18 + i * 0.36
        ch.add(soft_thud(0.85, 46, 0.45), ft, 0.8, 0.45 - 0.12 * i)
        ch.add(fur_swish(0.3, 0.18), ft - 0.12, 0.6, 0.4 - 0.12 * i)
    ch.add(soft_thud(0.6, 50, 0.4), 3.0, 0.65, 0.15)
    # the catch: paw meets gold — a soft contact, then nothing
    ob.add(soft_thud(0.6, 85, 0.25), T_CATCH, 0.7, -0.05)
    ob.add(filt(pitch(P('Anvil_Hit1_v1_Sum.wav'), -5), lp(2500)) * 0.12, T_CATCH + 0.005, 0.5, -0.05)
    ch.add(fur_swish(0.35, 0.25), T_CATCH - 0.25, 0.5, 0.1)
    # (freeze: only the wind)
    # the nudge upright + settle wobble
    ch.add(fur_swish(0.3, 0.15), T_UP0 - 0.05, 0.5, 0.1)
    ob.add(metal_thud(0.45, -8, 2200, 0.4), T_UP1, 0.55, -0.05)
    ob.add(metal_thud(0.15, -6, 2500, 0.2), T_UP1 + 0.16, 0.45, -0.05)
    # the flick: claw tap → whoosh → V lands
    ob.add(filt(pitch(P('Anvil_Hit1_v1_Sum.wav'), 12), lp(6000)) * 0.18, T_FLICK, 0.6, 0.3)
    ob.add(whoosh(0.32, 500, 1800, 0.3, 1.6, 8), T_FLICK + 0.02, 0.5, 0.3)
    ob.add(metal_thud(0.8, -9, 1800), T_V_LAND, 0.8, 0.3)
    # knights shuffle to their spots
    for i in range(6):
        ch.add(boot_step(0.35), 4.5 + i * 0.09, 0.4, -0.1 + 0.05 * (i % 2))

    # ── catapult ──────────────────────────────────────────────────────────────
    rat = P('Ratchet1-Slow_v1_rr1_Sum.wav')
    rat = filt(rat, hp(500))
    for i in range(2):     # two turns of the winch
        tt = T_CRANK0 + 0.08 + i * (T_CRANK1 - T_CRANK0) / 2
        ob.add(rat[: int(0.45 * SR)] * np.linspace(1, 0.2, int(0.45 * SR))[:, None], tt, 0.35, -0.45)
    ob.add(wood_creak(T_PIN - T_CRANK0, 0.45, 82), T_CRANK0 + 0.1, 0.55, -0.45)
    ob.add(rope_creak(T_PIN - T_CRANK0 - 0.2, 0.3, 16), T_CRANK0 + 0.25, 0.5, -0.4)
    for i in range(6):
        ch.add(boot_step(0.3, 0.9), T_CRANK0 + i * 0.18, 0.35, -0.45)
    # pin pulled: a short metal slide
    pin = filt(noise(0.12, 21), bp(4200, 6)) * env_ad(int(0.12 * SR), 0.004, 0.03)
    ob.add(pin, T_PIN, 0.45, -0.45)
    ob.add(jingle(0.8), T_PIN + 0.02, 0.4, -0.45)
    # release: arm whoosh → thwack on the padded stop → rope whip
    ob.add(whoosh(0.16, 200, 900, 0.55, 1.2, 31), T_FIRE, 0.7, -0.4)
    thw = P('LogDrumLo_MedM_v2_rr2_Sum.wav')
    ob.add(thw, T_FIRE + 0.13, 0.75, -0.4)
    ob.add(soft_thud(0.7, 70, 0.3), T_FIRE + 0.13, 0.6, -0.4)
    ob.add(whoosh(0.18, 1500, 3500, 0.2, 2.5, 33), T_FIRE + 0.05, 0.35, -0.4)
    ob.add(wood_creak(0.35, 0.25, 110), T_FIRE + 0.2, 0.4, -0.4)
    # the crown's air (pan follows the flight, left → centre)
    fl = T_LAND - T_LAUNCH
    wsh = whoosh(fl, 350, 900, 0.28, 1.1, 41)
    n = len(wsh)
    pan = np.linspace(-0.45, 0.0, n)
    st = np.stack([wsh * np.cos((pan + 1) * np.pi / 4), wsh * np.sin((pan + 1) * np.pi / 4)], 1) * np.sqrt(2)
    ob.add(st, T_LAUNCH, 0.45, 0.0)
    # landing: clear, soft metallic chime + a small seat clunk; the plaque drops into its hook
    ob.add(chime_soft(1.0), T_LAND, 0.55, 0.0)
    ob.add(metal_thud(0.35, -4, 3000, 0.3), T_LAND, 0.5, 0.0)
    ob.add(filt(pitch(P('Anvil_Hit1_v1_Sum.wav'), 3), lp(3500)) * 0.22, T_LAND + 0.11, 0.55, -0.1)

    # cheers: hops, jingles, archer's claps
    for t0, pn in ((T_CHEER, -0.2), (T_CHEER + 0.1, 0.05), (T_CHEER + 0.25, 0.35)):
        for d in (0.32, 0.68):
            ch.add(boot_step(0.45), t0 + d, 0.45, pn)
            ch.add(jingle(0.9), t0 + d + 0.01, 0.5, pn)
    for i in range(7):
        ch.add(clap(0.6), T_CHEER + 0.08 + i * 0.156, 0.45, -0.45)
    # the yawn
    ch.add(yawn(T_YAWN1 - T_YAWN0 + 0.25, 1.0), T_YAWN0 - 0.05, 0.55, 0.15)
    ch.add(fur_swish(0.5, 0.1), T_YAWN1, 0.4, 0.15)

    # ── ambience: soft courtyard air, banners, one far bird ─────────────────
    wind = noise(DUR + 0.5, 101, 'brown')
    wind = filt(wind, lp(500), hp(40))
    tt = np.arange(len(wind)) / SR
    wind *= 0.6 + 0.4 * np.sin(2 * np.pi * 0.17 * tt + 1) * np.sin(2 * np.pi * 0.05 * tt)
    am.add(E.stereo(wind, 1.0), 0.0, 0.35, 0.0)
    flap = filt(noise(DUR + 0.5, 102), bp(700, 0.9))
    flap *= np.clip(0.4 + 0.6 * np.sin(2 * np.pi * 0.9 * tt) * np.sin(2 * np.pi * 7.3 * tt + np.sin(2 * np.pi * 0.4 * tt)), 0, 1)
    am.add(E.stereo(flap, 0.6), 0.0, 0.05, 0.25)
    for t0, f in ((0.6, 3900), (0.8, 4300), (5.0, 3600), (8.3, 4100)):
        n_ = int(0.11 * SR)
        x = np.arange(n_) / SR
        fm = f * (1 + 0.18 * np.sin(2 * np.pi * 22 * x)) * (1 - 0.15 * x / 0.11)
        bird = np.sin(2 * np.pi * np.cumsum(fm) / SR) * np.sin(np.pi * x / 0.11) ** 2
        am.add(bird, t0, 0.012, 0.6 if f > 4000 else -0.6)

    out = {}
    n = int(DUR * SR)
    room = E.reverb_ir(0.9, 0.012, size=1.4, seed=8, bright=5000)
    out['foley_char'] = E.wet(ch.buf[:n], room, 0.12)
    out['foley_obj'] = E.wet(ob.buf[:n], room, 0.14)
    out['ambience'] = am.buf[:n]
    fade = np.ones(n)
    k = int(0.4 * SR)
    fade[-k:] = np.linspace(1, 0, k)
    for kk in out:
        out[kk] = out[kk] * fade[:, None]
    return out


if __name__ == '__main__':
    o = build()
    for k, v in o.items():
        E.write_wav(f'{k}_test.wav', v / (np.abs(v).max() + 1e-9) * 0.8)
        print(k, np.abs(v).max())
