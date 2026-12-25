# Private character ability validation (25 Dec)
Not user delivery / not a final short. Branch quality-v3-review only.

14 individually staged contact exercises (original Yellow Hero and 13 guests):
sword vs bronze gong, Sonic spin dash vs wooden barrier, SpongeBob karate chop
vs pad, Tom mallet vs lever, Naruto rotating blue orb vs receiver, Goku beam vs
receiver, Pikachu cheek spark vs lamp, Oggy fly swatter vs target, Shinchan kick
vs foam pad, Ben10 watch glow vs scanner gate, Doraemon air cannon vs stack,
Motu power punch vs spring target, Patlu staff vs lever, Bheem gold shockwave
vs latch. Visible anticipation, action and target state change, then recovery.
All effects start at character anchors; explicit target and timing required.
Not actual combat against living targets. Ability_event adapts a normalized
action time to story director's actual start/contact/recovery, with explicit
visible target and semantically limited cue mapping.

Nine supplied guest sheets informed stylized redraws; Doraemon, Motu, Patlu
and Chhota Bheem are only illustrative, based on descriptions, not verified
sheet-identical. All guest face geometry is code-native. Added expressive
CHEER (silent, hands outside face), improved low slide pose, independently
folding Pikachu ears and tail, and original Hero slide/climb/point/cheer states.
13 guest ×19 labels ×4 frame cases = 988 geometry/anchor tests, plus 130 motion
comparisons and 13 mirror-anchor tests. All 14 character silhouettes tested
for jump apex and clearance under a real beam-sized test obstacle. Ladder test
uses alternating planted rung contacts with fixed-length limb IK; contact
errors reported, not proof of final human-like motion.

Private test montage is for isolated recorded sound/effect QA only, with
deliberately quiet ambience, no background score. Consequently its RMS
near-silence and integrated loudness are not comparable to a narrative mix.
Do NOT ship or claim release from this. Original 33.1-second Forest Shadow V12
remains the private narrative candidate with music/foley and passed technical
checks (-20.3 LUFS, -3.6 dBTP). Actual listening was unsupported in this runtime;
do not claim actual perceptual audio comfort or 100% final quality. No unfinished
clip was sent to user.

Private commands:
  python scripts/test_guest_rig_v3.py
  python scripts/ability_trials.py --preview --output /tmp/private-contact.jpg --report /tmp/contact.json
  python scripts/ability_trials.py --faces --output /tmp/private-faces.jpg
  python scripts/ability_trials.py --plan --output /tmp/private-plan.json
  python scripts/traversal_validation.py --report /tmp/clearance.json --out /tmp/private-clearance.jpg
  python scripts/ladder_validation.py --report /tmp/ladder.json --preview /tmp/private-ladder.jpg

All real recorded Foley is supplied separately through the private sound bank
and mixer. No raw user reference photos, audio source recordings, private QA
video, or private contact sheets were committed to the public repository.

## Latest actual internal QA
- Source branch commit f9e08de2372fe559b0fac20af67fe951340c0778.
- 14 ability-contact distance checks: maximum 7 world px at sampled impact
  (hand/toe center to target surface), not proof every preceding frame contacts.
- Ability V5 private 67.2 s 720x1280 30fps AAC decode verified, 51 matched Foley
  cues zero skipped; no score deliberately for isolated test. Near-silence 72.3%,
  -32.7 LUFS and -10.9 dBTP are not acceptable for a narrative track; only this
  test intentionally isolates foreground Foley. V12 story mix remains separate.
- 14 clearance tests x124 sampled pose frames = 1736. Slide fits beam with
  >=31 world px safety allowance, jump apex clears 48px obstacle by >=62px.
  This is an apex/pose clearance check, not a proof of every frame of a full path.
- 14 ladder rig tests, 1904 planted world contacts, maximum error 0.48 world px.
  Contact sheets visually inspected; still stylized articulation, not full
  human-level quality.
- Corrected Cheer face obstruction, added independent folded Pikachu ears/tail.
  988 pose/anchor cases, 130 motion differences, 13 mirrors passed after changes.
- V5 encoded contact/recovery frames visually reviewed; final story remains
  unreleased. Actual listening unavailable. Avoid repeated automated rerenders
  without new perceptual evidence or creative direction. Paused daily delivery
  and the superseded ability-validation one-off, as user requested no previews.
