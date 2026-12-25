# V3 articulated guest library

Source-only Pillow rig implementation. The unchanged original Yellow Hero
continues to be drawn by the existing project's original articulated actor
rig. This module implements the 13 guests in a matching flat cartoon style.
No pose sheet or photograph is composited into a video.

Nine guest designs are stylized redraws from the supplied references. Doraemon,
Motu, Patlu and Chhota Bheem are illustrative interpretations of the written
brief because matching pose sheets were not supplied; do not claim exact
reference validation for those four. The faces, proportions and outfits are
not pixel-identical reproductions.

The renderer has 18 labels. The original IDLE WALK RUN JUMP SLIDE CLIMB ATTACK
TALK labels remain compatible; additional SAD SCARED HUG CARRY GRIP BRACE CHARGE
SPIN POINT FALL poses support readable story actions. Shoulder/elbow, hip/knee,
hands/feet, body and head have stable, independently animated geometry. RUN,
WALK, CLIMB and CARRY use continuous cycles; Naruto has a characteristic
arms-back run, and Pikachu runs on four legs. Sonic has a tucked, rotating
articulated SPIN pose. All thirteen signatures are represented (independent
FX and prop layer where appropriate, physical action alone for Shinchan and
SpongeBob). User-specific sound design is separate. In noncombat scenes use
ability=False to avoid displaying irrelevant spell effects.

Usage:
    from guest_joint_rig import draw_guest, DESIGNS, POSE, ABILITY_INFO, REFERENCE_STATUS
    anchors = draw_guest(im, "sonic", x, y, face, "RUN", "SPIN", u, t,
                         height=150, ability=True)

Anchors head/hip/hand/far_hand/near_foot/far_foot are in world-space, including
mirroring, for contact timing, prop attachment and sound authoring.
Pose blending and cyclic movement are continuous, but foot locking is partial,
not a physically solved IK system. Gait speed must be timed to the storyboard's
actual horizontal movement; contacts for two actors, ladder rung placement and
prop grips must be choreographed, and special FX should be turned on only at
the causal beats. A gesture is not a quality guarantee for a whole story.

Private QA images are local-only. Run python test_rig.py; the test exercises
all 18 poses of all 13 guests through transitions; it does not establish
subjective viewer satisfaction or "100%" reference match. Further face/pose
feedback and actual multi-actor video QA remain necessary.
