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
