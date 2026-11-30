# Self-review: ROYAL WORKSHOP (intro v3)

Scored against the brief's final quality checklist (§16). Honest scores, 5 = done well.

| # | Criterion | Score | Notes |
|---|---|---|---|
| 1 | The bear's personality reads in his face | 4 | Visible amber eyes, lids, brow ridges and a real jaw. Six expressions are used in the timeline (bored → notices → stares down → annoyed → yawn → one eye closes). Weak spot: fully closed lids bulge slightly because the eyeballs sit proud of the face. |
| 2 | Soldiers don't look like glossy toys or robots | 3.5 | One skinned body, no ball joints, cloth/leather/boots, matte painted-edge armour, faces. In the golden scene light the steel reads matte. Under neutral studio light (the design sheet) the helmets still look somewhat silver. They are deliberately chunky "big-head" figures. |
| 3 | Fur, armour, cloth, leather and metal read as different materials | 4 | Fur: sculpted locks and strands. Cloth: weave and sheen. Leather: grain and worn edges. Gold: brushed, champagne edges, gold-tinted grazing reflections. Stone and wood have their own looks. |
| 4 | It feels like a medieval fantasy world | 4 | A sandstone castle wall with a gate, blue slate towers, royal banners, a cobbled courtyard and workshop props. |
| 5 | The background is rich but doesn't steal focus | 4 | Background haze and a shallow DOF. Weak spot: the lower third is a large cobbled area (the site's bottom gradient and Start button cover most of it). |
| 6 | Top, bottom and sides are composed naturally | 4 | Towers frame the top corners and banners frame the bear. The action stays above the Start button zone (79–86 % of the height). The catapult is cropped at the left edge on purpose (foreground depth). |
| 7 | Soldiers and catapult aren't cut off or separated | 4 | The catapult and archer stand on the same courtyard ground in front of the pedestal (perspective, shadows). Nothing important is cut off in the final composition. |
| 8 | Movement has weight | 3.5 | The bear has heavy steps (bob, sway, small camera thuds). The A lands with a squash, the catapult arm hits its stop, and the crown follows a ballistic arc and settles. The knights' walk cycles are simple. |
| 9 | Comedy between the bear's and soldiers' actions | 4 | Effortful knights (slip, bonk, brace) against a one-paw catch, a 0.44 s stare with the music cut, a one-finger nudge, the annoyed flick, and the yawn while everyone cheers. |
| 10 | Music and effects feel like one animation | ? | Built and measured, not listened to (see below). |
| 11 | The last frame works as a landing image | 4 | AAV with the crown, the bear with one eye closed, cheering knights, KINGDOM 1974, banners and towers. |

## Sound: what was verified and what wasn't

- **Measured:**
  - Full mix: −17.0 LUFS integrated, true peak −1.5 dBTP.
  - Music-only version: −17.0 LUFS, −2.3 dBTP.
  - The music drops by about 12 dB during the stare (3.22–3.66 s).
  - A transient scan found no clicks; one truncation click in the crown-landing chime was found this way and fixed.
  - The spectrogram (`out/audio/spectrogram.png`) matches the event timeline.
- **Not verifiable here:** I can't listen to audio in this environment. The mix balance, the natural sound of the synthesised yawn and the musical feel are untested by ear and need a listen. The stems are separate, so any of them can be re-levelled in `audio/mix.py` (`LEVELS`).
- The music uses real recorded instruments: VSCO 2 Community Edition samples, CC0 (public domain). The Foley mixes synthesised layers with a few of those percussion samples.

## Known limitations / next steps if wanted

- The bear's closed eyelids bulge a little.
- The helmets read silver in neutral light.
- The soldiers' walk cycles are basic.
- The crown spends a few frames of its tumble showing its underside.
- The yawn is synthesised (no recorded animal voice), so it may need a different take after a listen.
