# The Ghost With Yellow Shoes / Haunted Prank

Original 33-second silent horror-comedy narrative. Yellow Hero and Oggy flee
a ghost, use a low passage to snag its costume, unhook it with Oggy's signature
swatter and reveal Shinchan. Oggy tries a harmless reverse prank, trips into
a chest, and his friends pull him out. Clear physical cause and effect rather
than copying a reference short. Original code-native artwork.

The scene uses the enhanced articulated guest/hero rigs, world-distance foot
targets for visible approaches, a rotating articulated body for the comic fall,
and the exact far-foot world anchor for the rescue grasp. The source does not
bundle private reference sheets or audio samples. The soundtrack is an original
procedurally composed score plus private recorded Foley from the separately
stored bank. No existing copyrighted music used. Technical audio mix and visual
contact sheets are reviewed, but subjective listening remains unverified.

Private local render commands (from repository scripts directory):
```sh
python sheet_prank.py --plan --output /tmp/prank-plan.json
python sheet_prank.py --preview --output /tmp/contact.jpg
python prank_original_score.py --output /tmp/score.wav
python sheet_prank.py --output /tmp/prank-silent.mp4
```
The private bank and mixer supply scene-specific Foley/mix, not the public repo.
Daily production workflow remains unchanged.
