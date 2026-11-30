"""Fetch the CC0 VSCO 2 Community Edition samples used by the score (github.com/sgossner/VSCO-2-CE)."""
import os, urllib.parse, urllib.request, sys
BASE = 'https://raw.githubusercontent.com/sgossner/VSCO-2-CE/master/'
F = []
for n in ('A2', 'A3', 'B2', 'B4', 'C4', 'D3', 'D5', 'E4', 'F#3', 'G2', 'G4'):
    F += [f'Strings/Violin Section/Pizz/VlnEns_Pizz_{n}_v2_rr1.wav', f'Strings/Violin Section/Pizz/VlnEns_Pizz_{n}_v2_rr2.wav']
for n in ('C1', 'E1', 'G1', 'B1', 'D2', 'F2', 'A2', 'C3', 'E3', 'G3'):
    F += [f'Strings/Cello Section/pizzT/pizzT_{n}_v2_RR1.wav']
for n in ('A#2', 'A#3', 'A#4', 'D2', 'D3', 'D4', 'D5', 'F2', 'F3', 'F4', 'F5'):
    F += [f'Woodwinds/Clarinet/stac/DCClar_stac_{n}_v2_rr1_sum.wav', f'Woodwinds/Clarinet/stac/DCClar_stac_{n}_v2_rr2_sum.wav']
for n in ('F3', 'A#3', 'D4', 'F4', 'A#4', 'D5'):
    F += [f'Woodwinds/Clarinet/susLong/DCClar_susLong_{n}_v2_rr1_sum.wav']
for n in ('A1', 'A2', 'C2', 'C3', 'C4', 'E2', 'E3', 'F1', 'G2', 'G3'):
    F += [f'Woodwinds/Bassoon/stac/PSBassoon_{n}_v2_rr1.wav', f'Woodwinds/Bassoon/stac/PSBassoon_{n}_v2_rr2.wav']
for n in ('C2', 'G2', 'C3', 'D#3', 'A3'):
    F += [f'Woodwinds/Bassoon/sus/PSBassoon_{n}_v1_1.wav']
for n in ('G2', 'B2', 'D3', 'F#3', 'A3', 'C4', 'E4', 'G4', 'B4', 'D5'):
    F += [f'Strings/Violin Section/susVib/VlnEns_susVib_{n}_v1.wav']
for n in ('D3', 'F#3', 'A3', 'C4'):
    F += [f'Strings/Violin Section/Trem/VlnEns_Trem_{n}_v1.wav']
for n in ('F2', 'A2', 'C3'):
    F += [f'Strings/Cello Section/susvib/susvib_{n}_v1_1.wav']
for n in ('G4', 'C5', 'G5', 'C6', 'G6', 'C7'):
    F += [f'Percussion/Glock/glock_medium_{n}.wav']
for n in ('C3_mf', 'E3_mf', 'G3_mf', 'D4_mf', 'F4_mf', 'A4_mf', 'C5_mf', 'E5_mf', 'G5_mf', 'B5_mf', 'D6_mf', 'F6_mf'):
    F += [f'Strings/Harp/KSHarp_{n}.wav']
F += ['Percussion/' + x for x in (
    'LogDrumHi_MedM_v2_rr1_Sum.wav', 'LogDrumHi_MedM_v2_rr2_Sum.wav', 'LogDrumLo_MedM_v2_rr1_Sum.wav',
    'LogDrumLo_MedM_v2_rr2_Sum.wav', 'Claves1_Hit_v2_rr1_Sum.wav', 'Claves1_Hit_v2_rr2_Sum.wav',
    'Triangle3-Hit_v1_rr1_Sum.wav', 'Triangle3-Hit_v2_rr1_Sum.wav', 'TB_hit_C4_v4_rr1.wav', 'TB_hit_G4_v4_rr1.wav',
    'TB_hit_C5_v4_rr1.wav', 'TB_hit_F5_v3_rr1.wav', 'Ratchet1-Crank_v1_rr1_Sum.wav', 'Ratchet1-Slow_v1_rr1_Sum.wav',
    'Ratchet1-Fast_v1_rr1_Sum.wav', 'Guiro-Slow_v1_Sum.wav', 'Guiro-M_v1_Sum.wav', 'Anvil_Hit1_v1_Sum.wav',
    'BDrumNewhit_v2_rr1_Sum.wav', 'BDrumNewhit_v1_rr1_Sum.wav', 'Timpani5_Hit_v1_rr1_Sum.wav',
    'susCymb1-cresc-Short_v1.wav', 'Tamb1-Shake_v1_rr1_Sum.wav', 'bassdrum_rub1_v1.wav', 'vibraring_v1_rr1.wav')]
out = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'samples')
tot = 0
for p in F:
    dst = os.path.join(out, p.replace('/', '__'))
    if os.path.exists(dst) and os.path.getsize(dst) > 1000:
        tot += os.path.getsize(dst)
        continue
    url = BASE + urllib.parse.quote(p)
    try:
        urllib.request.urlretrieve(url, dst)
        tot += os.path.getsize(dst)
    except Exception as e:
        print('FAIL', p, e)
print(len(F), 'files', round(tot / 1e6, 1), 'MB')
