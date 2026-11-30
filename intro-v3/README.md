# ROYAL WORKSHOP — AAV intro v3

A 9-second original animation for the AAV BT1 landing page. Small knights assemble a
giant gold **AAV** in a royal courtyard, and the second A tips over them. A huge bear
stops it with one paw, stares down at them, and flicks the upside-down V the right way
up. The archer cranks a catapult and fires the crown in a long arc onto the A. The
landing jolts the crooked **KINGDOM 1974** plaque level, the knights cheer, and the
bear yawns and slowly closes one eye.

It keeps v2's story and humour but rebuilds the characters, materials, set, lighting,
camera and sound. Everything is procedural (Blender 5.1 EEVEE, Python). Nothing reuses
the old intro clip, the old landing art or any game asset. v2 (`../intro-v2`) is
untouched.

## Deliverables (`out/`, git-ignored)

| File | What |
|---|---|
| `aav-intro-v3-master.mp4` | 1080×1920, 30 fps, 270 frames, H.264 yuv420p CRF 16, AAC 48 kHz stereo (full mix), faststart |
| `aav-intro-v3.mp4` | web: 720×1280, full mix |
| `aav-intro-v3-muted.mp4` | web: 720×1280, no audio track. The site autoplays this (it stays muted). |
| `aav-intro-v3-music.mp4` | web: music only (for comparing the sound versions) |
| `aav-intro-v3-poster.webp` | the last frame, used as the new landing still |
| `aav-intro-v3-storyboard.jpg` | 14 timeline frames |
| `compare-v2-v3.jpg` | v2 and v3 side by side at the same story beats |
| `sheet-bear.jpg`, `sheet-soldiers.jpg` | character design sheets: turnaround and expressions |
| `look-ABC.jpg` | the three environment/lighting options for the final keyframe |
| `audio/stem_*.wav`, `audio/mix_*.wav` | separate stems (music, ambience, character Foley, object Foley) and the mixes |
| `audio/loudness.txt`, `audio/spectrogram.png` | measured loudness and a visual check of the soundtrack |
| `royal_workshop.blend` | the full animated scene |

## What changed from v2, and how

**The bear** is one sculpted, skinned body instead of stacked balls.
- **Body:** implicit-surface metaballs (skull, brow slope, long muzzle, cheek ruff, hump, heavy chest, big paws) fused with a voxel remesh. The joints are filleted, and it's skinned to an armature whose weights come from the same fields.
- **Fur:** flow-aligned, shingled locks sculpted into the mesh (bigger on the neck, shoulders and cheeks, short on the face). It's painted with per-clump strand lines, light tips and dark roots, so it doesn't read as plastic or felt.
- **Face:** the eyes are fully visible, with an amber iris, upper and lower lids, movable brow ridges and a real jaw opening.
- **Expressions:** bored, noticing, looking down, annoyed (asymmetric brows), yawning, and one eye closed. Only the small parts move, so the whole head never warps.
- **Easter egg:** the Bear Trap shackle is still on his wrist.

**Soldiers** use the same organic method, with stylised big-head proportions.
- **Bodies:** one skinned body each (tunic, sleeves, trousers, gloves, boots), so there are no ball joints.
- **Armour:** matte, rigid pieces (helmets, breastplates, layered pauldrons, knee cops) with hand-painted worn edges and dark crevices instead of chrome.
- **Materials:** blue woven cloth, grained leather and muted gold trim.
- **Faces:** every soldier shows a face with eyes, lids, brows and a mouth.
- **Who's who:**
  - **K1** wears a kettle hat and a short cape.
  - **K2** is stocky, with a crooked barbute, a ginger moustache and a round shield.
  - **K3**, the rope-hand, has an ivory tunic, a leather vest and a feathered cap.
  - **The archer** uses the same design language (blue hood and cloak, jerkin, quiver, bracers).

**The courtyard:**
- **Ground:** individually modelled cobbles with moss in the joints.
- **Pedestal:** a cut-stone base with a bolted bronze-and-navy-enamel plaque.
- **Castle:**
  - A sandstone wall with an arched gate and crenellations.
  - Blue slate towers framing the top corners.
  - Royal banners with a crown emblem, moving in the wind.
- **Beyond:** trees behind the wall, hazy mountains and painted clouds.
- **Workshop props:** a workbench, crates, a barrel, a rope coil and a mallet, each placed where a workshop would keep it.
- **Depth:** background objects fade with distance, and a shallow depth of field softens the foreground.

**Camera:**
- **0–2 s:** starts close on the knights.
- **2–3.5 s:** widens as the bear arrives.
- **Crown flight:** a small lift follows the crown.
- **7–9 s:** settles into the stable brand composition.

All key action stays above the site's Start button (≈79–86 % of the screen height).

## Art direction: three looks, one choice

The characters stayed the same in all three; only the environment and light changed (`look-ABC.jpg`).

| | A: bright kingdom plaza | B: lush royal workshop | C: castle walls + blue banners |
|---|---|---|---|
| Light | high warm morning sun | softer sun, greener | low golden-morning raking sun |
| Materials | read well | read well | best: raking light shows fur locks, armour edges, cloth weave and stone relief |
| Set | clean, a little flat | ivy reads as artificial puffs | four banners frame the bear, the most royal look |
| Brand fit | good | busy | warm gold against royal blue, the most premium |

**Picked: C.**

## Story and timing (9.0 s)

| Time | Beat |
|---|---|
| 0.0–1.5 | Two knights shove the first A home. One slips and recovers, and the front one bonks his helmet on it. |
| 0.9–2.45 | The rope-hand lowers the second A and gets dragged onto his tiptoes. It lands and he sits down hard. |
| 1.95–3.0 | Meanwhile a huge bear ambles in from the right (heavy steps). |
| 2.6–3.1 | The A tips over onto the knights, who panic and brace. |
| 3.12 | The bear stops it with **one paw**. |
| 3.22–3.66 | **The stare**: the knights look up and the bear looks down. The music stops. |
| 3.7–4.0 | He nudges it upright with one finger. |
| 4.05–4.8 | Annoyed, he flicks the upside-down Λ into a V. |
| 4.15–5.42 | The archer cranks the winch twice (the wood strains, the rope goes taut), then pulls the release pin. |
| 5.47–6.66 | The arm slams into its stop. The crown flies a long arc while the knights' heads follow it one after another. |
| 6.66 | It lands on the A. A small squash and wobble, and the jolt drops the crooked plaque level. |
| 6.8–7.9 | The knights cheer, each in his own way. The bear yawns, low and slow. |
| 8.05–9.0 | One eye slowly closes. The final second is a stable brand composition (the poster). |

## Sound

The video works without sound. Sound adds:
- **Music** (an original 9-second cue, F major):
  - **Instruments:** pizzicato strings, bassoon, clarinet, harp, glockenspiel, soft strings and wooden percussion.
  - **Samples:** VSCO 2 Community Edition, licensed CC0 (public domain): github.com/sgossner/VSCO-2-CE.
  - **Sync:** the tempo puts the crown landing on a downbeat.
  - **Mickey-mousing:** the bassoon walks down with the lowered A, and a clarinet "whoops" marks the slip.
  - **Silence:** the music stops dead for the stare.
  - **Ending:** a soft harp and glockenspiel signature instead of a fanfare.
- **Foley**, synced to the contact frames:
  - **Knights:** leather boots on stone and armour jingle.
  - **Letters:** gold scraping and landing on stone.
  - **Rope** creak.
  - **The bear:** soft heavy footfalls and fur.
  - **The catapult:** winch ratchet, timber strain, pin, a thwack on the padded stop, and the rope whip.
  - **The crown:** its air in flight, then a clear but soft chime on landing.
  - **The plaque** dropping into its hook.
  - **Claps.**
  - **A low, natural yawn** (synthesised from glottal pulses and formants).
- **Ambience:** light courtyard wind, cloth banners and a distant bird, kept under everything else.

Stems are written separately (`out/audio/stem_music|ambience|foley_char|foley_obj.wav`).
Mix: −17 LUFS integrated, true peak below −1 dBTP (see `out/audio/loudness.txt`). The
level comes from gain and soft limiting only where needed, with no heavy compression.

## Render it again

Requirements: Blender 5.1, Python 3 with `numpy` and `opencv-python`, and ffmpeg.

```bash
cd intro-v3/blender
B="C:/Program Files/Blender Foundation/Blender 5.1/blender.exe"
# 1. frames (about 25 min on a GTX 1660 SUPER)
"$B" -b --factory-startup -P scene3.py -- --var C --anim --res 1080 --samples 48 --mblur --out ../out/final/f_ --save ../out/royal_workshop.blend
# 2. sound (downloads the CC0 samples once, about 125 MB, into audio/samples/)
cd ../audio && python fetch_samples.py && python mix.py
# 3. videos, poster, storyboard, v2/v3 comparison
cd .. && python scripts/encode3.py
# a still / a quick low-res preview / the other looks
cd blender && "$B" -b --factory-startup -P scene3.py -- --var C --still 269 --res 1080 --out ../out/still.png
"$B" -b --factory-startup -P scene3.py -- --var C --anim --res 270 --samples 8 --out ../out/prev/p_
"$B" -b --factory-startup -P scene3.py -- --var A --still 269 --res 720 --out ../out/kf_A.png
# design sheets
"$B" -b --factory-startup -P sheet_bear.py -- ../out/sb 720
"$B" -b --factory-startup -P sheet_knights.py -- ../out/sk 720
```

Source files:

| File | What |
|---|---|
| `blender/lib3.py` | metaball sculpting, remesh, fillets, skinning, fur clumps, curvature |
| `blender/mats3.py` | hand-painted PBR materials (armour, gold, cloth, leather, fur, stone, foliage, banner, haze) |
| `blender/bear3.py` | the bear and its expression set |
| `blender/knight3.py` | the soldiers |
| `blender/props3.py` | letters, pedestal, plaque, crown, catapult |
| `blender/env3.py` | courtyard, castle, banners, vegetation, sky |
| `blender/scene3.py` | assembly, the three looks, camera, CLI |
| `blender/anim3.py` | the performance (all timing in one block) |
| `audio/engine.py` | sampler, EQ and reverb |
| `audio/score.py` | music |
| `audio/foley.py` | Foley and ambience |
| `audio/mix.py` | stems and loudness |
| `scripts/encode3.py` | encoding |

## Website

v3 is the live landing intro. `MainLanding.tsx` plays `src/assets/aav-intro-v3-muted.mp4`
over `src/assets/aav-intro-v3-poster.webp`, with a Start button made like the KINGDOM 1974
plaque (`.cta-royal` in `src/index.css`). In dev builds, `?intro=v1` (the original clip)
and `?intro=v2` still show the earlier intros for comparison. To update the site after a
re-render, copy those two files from `out/` into `src/assets/`.
