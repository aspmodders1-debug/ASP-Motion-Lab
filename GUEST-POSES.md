# ASP Motion Lab — articulated guest mode (V2)

The lead stays the original orange-yellow visor/scarf hero. Nine guests are now
drawn as consistent 2D vector characters, with independently animated shoulders,
elbows, hands, hips, knees, feet, body lean and expressive faces. The animation
interpolates joint angles and repeats continuous run/walk/climb cycles instead
of replacing eight whole reference-sheet pictures. These are simplified
redraws based on the user references, not pixel-identical reproductions.
The private reference bank remains separate. No user-supplied source images
or sound effects are committed to the repository.

Supported: Sonic, SpongeBob, Tom, Naruto, Goku, Pikachu, Oggy, Shinchan, Ben 10.
Requested but not yet rigged: Doraemon, Motu, Patlu, Chhota Bheem (reference sheets
not supplied). The original eight pose labels remain supported; new expressive
SAD, SCARED and HUG states are available.

## Stories

Five independently authored non-combat plots: friendship (bridge), learning
(heavy stone), emotional (little light), horror (shadow reveal), comedy (spring).
The separate combat director retains the vault fight. These are templates,
not unlimited automatically generated stories.

Render with privately supplied sound bank ZIP:
```sh
python scripts/guest_story.py --guest sonic --genre friendship --sound-pack /private/user-sfx.zip --output /private/guest-short.mp4
```
Combat (private reference bank still required for the legacy validation layer):
```sh
python scripts/guest_director.py --guest sonic --pose-pack /private/guest-poses.zip --sound-pack /private/user-sfx.zip --output /private/combat-short.mp4
```
720×1280, 30 seconds, 30 FPS, action-matched SFX, no added music or spoken dialogue.
Daily 3 and Studio web app workflows are not changed by this private-render
upgrade. Raw reference sheets and supplied effects stay private.
