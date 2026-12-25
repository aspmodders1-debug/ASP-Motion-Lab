# ASP Motion Lab — guest character pose-lock mode

This is the **private-render** mode for the user's 2D vertical pixel-world adventure shorts.
The permanent lead is the original orange-yellow visor/scarf hero. A guest is optional.
Each scene uses the exact labeled reference pose; no outfit, palette, face, body
proportion or character feature is fabricated. The 8 supported pose labels are
IDLE, WALK, RUN, JUMP, SLIDE, CLIMB, ATTACK and TALK. TALK can be silent expression.
Guest art is a reference-sprite layer with constant character scale and animated
root movement, not a fully articulated guest skeleton; the lead and enemies use
the articulated combat rig.

The private bank currently contains nine supplied sheets (72 poses): Sonic,
SpongeBob, Tom, Naruto, Goku, Pikachu, Oggy, Shinchan, Ben 10. Four requested
guest sheets are not supplied: Doraemon, Motu, Patlu, Chhota Bheem. Missing
references fail explicitly, rather than inventing an outfit. The original
hero is always available through code.

The story engine chooses the labeled pose and enacts the guest's signature
attack in the team's action, synchronizing supplied sound effects. Scene planning
metadata is saved automatically; no copy-paste prompt is required.

## Render

Run on an authorized private computer with the private user-supplied pose and
sound-bank ZIPs present:

```sh
python scripts/guest_director.py --guest sonic --pose-pack /private/guest-poses.zip --sound-pack /private/user-sfx.zip --output /private/guest-short.mp4
```

The output is vertical 720x1280, exact 30 seconds at 30 FPS, silent expressive
dialogue poses and existing supplied SFX only. The sample choreography uses
sword clashes, low-trap slide, jump, climbing and a chest encounter.
The regular GitHub Daily 3 workflow is not changed: a public runner cannot
safely access or publish the private reference pack. Raw input images, extracted
sprites, sound bank and demo renders must stay private; the public repository
contains only source and a synthetic test.

Run `python scripts/test_guest_pose_bank.py` to verify the source-only mode.
