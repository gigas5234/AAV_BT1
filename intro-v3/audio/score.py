"""ROYAL WORKSHOP — original 9-second score (F major, light orchestral).

Pizzicato strings, bassoon, clarinet, harp, glockenspiel, soft strings and wooden
percussion (VSCO 2 CE samples, CC0). The tempo (beat = 0.5123 s) puts the crown landing
(6.66 s) on a downbeat. The music stops dead for the bear/knights stare (3.22–3.66 s)
and ends on a soft harp + glock "signature" instead of a fanfare.
"""
import numpy as np
import engine as E
from engine import Inst, Track, SR

DUR = 9.0
B = 0.5123          # one beat
E8 = B / 2          # eighth

# timing (mirrors blender/anim3.py)
T_SLIP, T_A1_STOP, T_A2_LAND = 0.82, 1.5, 2.45
T_TIP0, T_CATCH, T_FREEZE0, T_FREEZE1 = 2.62, 3.12, 3.22, 3.66
T_UP0, T_UP1, T_ANNOY, T_FLICK, T_V_LAND = 3.7, 3.98, 4.05, 4.42, 4.78
T_CRANK0, T_CRANK1, T_PIN, T_FIRE, T_LAUNCH, T_LAND = 4.15, 5.2, 5.42, 5.47, 5.6, 6.66
T_CHEER, T_YAWN0, T_YAWN1 = 6.8, 7.15, 7.85


def build():
    vpz = Inst('*Violin Section__Pizz*')
    cpz = Inst('*pizzT*')
    cls = Inst('*Clarinet__stac*')
    cll = Inst('*Clarinet__susLong*')
    bss = Inst('*Bassoon__stac*')
    bsl = Inst('*Bassoon__sus*')
    vsv = Inst('*Violin Section__susVib*')
    vtr = Inst('*Violin Section__Trem*')
    csv = Inst('*Cello Section__susvib*')
    glk = Inst('*Glock*')
    hrp = Inst('*Harp*', 0)
    P = lambda n: E.read_wav(E.os.path.join(E.SAMPLES, 'Percussion__' + n))

    T = {k: Track(DUR + 2) for k in ('strings', 'winds', 'harp', 'perc')}
    s, w, h, pc = T['strings'], T['winds'], T['harp'], T['perc']

    # ── A: the work march (0 → 2.45) ─────────────────────────────────────────
    bass = [(0, 41), (1, 48), (2, 46), (3, 48), (4, 41)]
    for n, m in bass:
        s.add(cpz.note(m, 0.45, 0.85), n * B, 0.9, -0.3)
    chords = {0: (69, 72), 1: (67, 72), 2: (70, 74), 3: (67, 76), 4: (69, 72)}
    for n in range(5):
        if n * B + E8 > T_A2_LAND - 0.1:
            break
        for m in chords[n]:
            s.add(vpz.note(m, 0.18, 0.5), n * B + E8, 0.55, 0.25)
    # bassoon: mischievous little march figure
    mel = [(0.0, 53), (2 * E8, 57), (3 * E8, 60), (4 * E8, 58), (5 * E8, 57), (6 * E8, 55), (7 * E8, 53)]
    for t, m in mel:
        if t < T_SLIP - 0.02 or t > T_SLIP + 0.15:
            w.add(bss.note(m, 0.16, 0.8), t, 0.85, -0.35)
    # the slip: a clarinet "whoops" (quick descending run)
    for i, m in enumerate((77, 74, 70, 65)):
        w.add(cls.note(m, 0.06, 0.75), T_SLIP + 0.045 * i, 0.8, 0.35)
    # temple-block ticks keep the work going
    for i in range(int(T_A1_STOP / E8)):
        t = i * E8
        if abs(t - T_SLIP) > 0.1:
            pc.add(P('Claves1_Hit_v2_rr%d_Sum.wav' % (1 + i % 2)), t, 0.07 if i % 2 else 0.11, 0.1)
    # A1 stops: a pizz "bonk"
    s.add(cpz.note(36, 0.4, 1.0), T_A1_STOP, 1.0, -0.2)
    pc.add(P('TB_hit_C4_v4_rr1.wav'), T_A1_STOP + 0.02, 0.35, 0.2)
    # the A2 is lowered: bassoon walks down the scale with it
    steps = [60, 58, 57, 55, 53, 52, 50, 48]
    for i, m in enumerate(steps):
        t = 1.0 + i * (T_A2_LAND - 0.12 - 1.0) / (len(steps) - 1)
        w.add(bss.note(m, 0.14, 0.65 + 0.03 * i), t, 0.8, -0.35)
    # A2 lands
    s.add(cpz.note(29 + 12, 0.6, 1.0), T_A2_LAND, 1.0, -0.2)
    pc.add(P('LogDrumLo_MedM_v2_rr1_Sum.wav'), T_A2_LAND, 0.55, -0.1)

    # ── B: tipping tension → catch → SILENCE ──────────────────────────────────
    dur_tr = T_CATCH + 0.06 - T_TIP0
    for m, pan in ((62, -0.2), (66, 0.0), (69, 0.15), (72, 0.3)):
        x = vtr.note(m, dur_tr, 1.0, release=0.05, attack=dur_tr * 0.8)
        s.add(x, T_TIP0, 0.42, pan)
    t = T_TIP0 + 0.12
    k = 0
    while t < T_CATCH - 0.04:
        w.add(cls.note(72 + (k % 2), 0.05, 0.4 + 0.5 * (t - T_TIP0) / dur_tr), t, 0.6, 0.35)
        t += 0.064
        k += 1
    # the catch: one plucked "plink" — then nothing
    s.add(vpz.note(86, 0.25, 0.9), T_CATCH, 0.7, 0.2)
    s.add(cpz.note(38, 0.3, 0.7), T_CATCH, 0.6, -0.2)
    # (3.22 → 3.66: silence)
    # the one-finger nudge: a low bassoon "boop", then the A settles
    w.add(bss.note(36, 0.22, 1.0), T_UP0 + 0.02, 0.95, -0.3)
    s.add(vpz.note(65, 0.2, 0.5), T_UP1, 0.45, 0.2)
    s.add(vpz.note(69, 0.2, 0.5), T_UP1 + 0.01, 0.45, 0.25)

    # ── C: the annoyed flick, the crank ───────────────────────────────────────
    w.add(bss.note(45, 0.12, 0.8), T_ANNOY, 0.85, -0.3)
    w.add(bss.note(41, 0.2, 0.75), T_ANNOY + 0.16, 0.85, -0.3)
    for i, m in enumerate((65, 69, 72, 77)):
        w.add(cls.note(m, 0.05, 0.75), T_FLICK - 0.12 + 0.04 * i, 0.75, 0.35)
    s.add(glk.note(93, 0.6, 0.5), T_FLICK, 0.4, 0.15)
    for m in (41, 53):
        s.add(cpz.note(m, 0.4, 0.9), T_V_LAND, 0.8, -0.2)
    for m in (65, 69, 72):
        s.add(vpz.note(m, 0.25, 0.7), T_V_LAND, 0.55, 0.2)
    pc.add(P('LogDrumHi_MedM_v2_rr1_Sum.wav'), T_V_LAND, 0.3, 0.1)
    # crank ostinato: C pedal in pizzicato eighths, upper voice climbing, getting louder
    t = T_V_LAND + E8
    up = [72, 74, 76, 77, 79, 81]
    i = 0
    while t < T_PIN - 0.02:
        x = (t - T_V_LAND) / (T_PIN - T_V_LAND)
        s.add(cpz.note(48, 0.12, 0.45 + 0.4 * x), t, 0.6, -0.25)
        s.add(vpz.note(up[min(i // 2, len(up) - 1)], 0.1, 0.35 + 0.45 * x), t + 0.004, 0.45, 0.25)
        if i % 2:
            w.add(cls.note(67 + min(i, 10), 0.06, 0.3 + 0.4 * x), t, 0.4, 0.35)
        t += E8
        i += 1
    pc.add(P('Claves1_Hit_v2_rr1_Sum.wav'), T_PIN, 0.3, 0.0)

    # ── D: launch + flight ────────────────────────────────────────────────────
    gl = [53, 57, 60, 65, 69, 72, 77, 81, 84, 89]
    for i, m in enumerate(gl):
        h.add(hrp.note(m, 0.8, 0.55 + 0.04 * i), T_FIRE + 0.022 * i, 0.65, 0.25)
    cy = P('susCymb1-cresc-Short_v1.wav')
    cy = E.fft_eq(cy, E.hp(1200))
    pc.add(cy[: int(0.9 * SR)] * np.linspace(1, 0, int(0.9 * SR))[:, None] ** 2, T_FIRE - 0.1, 0.12, 0.3)
    for m, t0 in ((72, T_LAUNCH), (76, T_LAUNCH + 0.36), (79, T_LAUNCH + 0.72)):
        s.add(vsv.note(m, 0.55, 0.6, release=0.25, attack=0.18), t0, 0.42, -0.1)
    s.add(csv.note(48, T_LAND - T_LAUNCH, 0.5, release=0.2, attack=0.3), T_LAUNCH, 0.35, -0.3)
    w.add(cll.note(77, T_LAND - T_LAUNCH - 0.1, 0.5, release=0.2, attack=0.25), T_LAUNCH + 0.1, 0.3, 0.35)
    for m, t0 in ((91, T_LAUNCH + 0.45), (96, T_LAUNCH + 0.7)):
        s.add(glk.note(m, 0.5, 0.35), t0, 0.22, 0.15)

    # ── E: the landing resolves (F major) ─────────────────────────────────────
    for m in (41, 48):
        s.add(csv.note(m, 1.15, 0.8, release=0.5, attack=0.02), T_LAND, 0.5, -0.3)
    for m in (65, 69, 72):
        s.add(vsv.note(m, 1.0, 0.75, release=0.5, attack=0.03), T_LAND, 0.4, 0.05)
    for i, m in enumerate((53, 57, 60, 65, 69)):
        h.add(hrp.note(m, 1.5, 0.75), T_LAND + 0.015 * i, 0.7, 0.25)
    s.add(cpz.note(41, 0.5, 1.0), T_LAND, 0.9, -0.2)
    s.add(glk.note(89, 1.2, 0.7), T_LAND, 0.45, 0.15)
    s.add(glk.note(93, 1.2, 0.5), T_LAND + 0.01, 0.3, 0.1)
    pc.add(P('Triangle3-Hit_v1_rr1_Sum.wav'), T_LAND, 0.16, 0.35)

    # cheer: a quick three-note "hooray" in thirds (bassoon + clarinet), pizz bounce
    for i, (lo, hi) in enumerate(((53, 69), (57, 72), (60, 77))):
        t = T_CHEER + 0.03 + i * 0.13
        w.add(bss.note(lo, 0.1, 0.8), t, 0.75, -0.3)
        w.add(cls.note(hi, 0.1, 0.8), t, 0.7, 0.35)
    for i, m in enumerate((41, 48, 41)):
        s.add(cpz.note(m, 0.2, 0.7), T_CHEER + 0.03 + i * 0.26, 0.6, -0.25)

    # the yawn: soft strings hold, the bassoon slides down with him
    for m in (69, 72):
        s.add(vsv.note(m, T_YAWN1 - T_YAWN0 + 0.3, 0.35, release=0.4, attack=0.3), T_YAWN0, 0.25, 0.0)
    w.add(bsl.note(48, 0.75, 0.45, release=0.25, attack=0.12, glide=-5), T_YAWN0 + 0.15, 0.35, -0.3)

    # ── F: the signature (8.0 → 9.0) ──────────────────────────────────────────
    for i, m in enumerate((53, 57, 60, 65, 69)):
        h.add(hrp.note(m, 1.2, 0.6), 8.0 + 0.06 * i, 0.6, 0.25)
    for i, m in enumerate((84, 89, 93)):
        s.add(glk.note(m, 0.9, 0.45), 8.18 + 0.15 * i, 0.3, 0.15)
    for m in (41, 48):
        s.add(csv.note(m, 0.7, 0.45, release=0.35, attack=0.25), 8.0, 0.32, -0.3)
    for m in (65, 69, 72):
        s.add(vsv.note(m, 0.7, 0.4, release=0.35, attack=0.25), 8.0, 0.22, 0.05)
    s.add(cpz.note(41, 0.3, 0.9), 8.64, 0.75, -0.2)
    s.add(vpz.note(65, 0.3, 0.7), 8.645, 0.5, 0.2)

    # ── mix the music bus ────────────────────────────────────────────────────
    ir = E.reverb_ir(1.5, 0.02, bright=7000)
    bus = (T['strings'].buf * 1.0 + T['winds'].buf * 0.95 + T['harp'].buf * 0.8 + T['perc'].buf * 0.9)
    bus = E.fft_eq(bus, lambda f: E.hp(45)(f) * E.shelf(9000, -2.5)(f) * E.shelf(250, 1.0, high=False)(f))
    bus = E.wet(bus, ir, 0.24)
    n = int(DUR * SR)
    bus = bus[:n]
    fade = np.ones(n)
    k = int(0.35 * SR)
    fade[-k:] = np.linspace(1, 0, k) ** 1.5
    return bus * fade[:, None]


if __name__ == '__main__':
    x = build()
    E.write_wav('music_test.wav', x / (np.abs(x).max() + 1e-9) * 0.8)
    print('ok', np.abs(x).max())
