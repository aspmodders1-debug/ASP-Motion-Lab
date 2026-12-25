# Quality rebuild — private review gate (V3 development)

This is an unfinished quality branch. Do not use it for automatic public
posting or deliver its test videos as finished. The owner's requested quality
gate is reference-based iterative review, not a claim of a numerical 100%.

## Changes underway
- Preserve Yellow Hero and replace the nine reference-pose sprite characters
  with articulated vector redraws. Four additional guests are illustrative
  from the written descriptions only: Doraemon, Motu, Patlu, Chhota Bheem.
- 13 guest rigs, 18 pose labels, independent moving joints, signature ability
  effects, stable faces/outfits, world-space hand/foot/head anchors.
- New silent narrative development: forest mystery, riderless motorcycle,
  projected shadow, flashlight blackout, electrical reveal, trapped kitten
  and cooperative log removal. Framing, close-ups, ability causality and
  contact choreography are under review.
- Real recorded Foley bank, with verified CC0 sources and selected private
  user-supplied sounds. Separate engine, event, ambience and original
  procedural score stems. No raw samples, user photos or rendered media in
  this public branch. Original score source only; no existing track copied.
- QA checker measures format, decode, blank/near-static frames, EBU loudness,
  non-silent windows and peak headroom. Subjective story clarity and audio
  listening remain mandatory review gates.

## Private test commands (on authorized render computer)
From repository root:
```sh
python scripts/test_guest_rig_v3.py
python scripts/forest_mystery_v3.py --plan --output /private/plan.json
python scripts/original_score_v3.py --output /private/score.wav
python scripts/mix_v3.py --plan /private/plan.json --bank /private/foley-bank --music /private/score.wav --out /private/mix.wav --report /private/mix-qa.json --stems /private/stems --strict
python scripts/forest_mystery_v3.py --output /private/visual.mp4
ffmpeg -i /private/visual.mp4 -i /private/mix.wav -map 0:v -map 1:a -c:v copy -c:a aac -movflags +faststart -shortest /private/review.mp4
python scripts/check_export_v3.py /private/review.mp4 38 --report /private/review-qa.json
```
The private bank is not bundled in this public repo. Render only on an authorized
local/private machine. Daily 3 and web Studio are intentionally unchanged until
the new quality gate has been satisfied; automatic delivery is paused separately.
