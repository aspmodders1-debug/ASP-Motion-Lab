# ASP Motion Lab — original voxel character/prop bank

This code-native Pillow sprite catalog contains 25 independently drawn supporting
characters and 44 props/materials. It is designed for the existing 2.5D scene
renderer, not as actual game sprites; no third-party artwork, game textures,
logos, watermarked reference pictures or audio are embedded. The existing
original stick hero rig is separate and unchanged.

## Usage

Copy `scripts/v6_character_catalog.py` into the renderer's scripts directory.
Both calls accept an existing `PIL.ImageDraw.Draw` surface, position in scene
pixels, animation time in seconds and positive scale. `face=1` points right;
`face=-1` mirrors the silhouette; `x` is the sprite's centre and `y` is its
ground/pivot (feet or bottom). Draw backgrounds first, then far objects, then
actors/foreground props; this helper does not manage occlusion or story logic.

```python
from v6_character_catalog import draw_creature, draw_prop
draw_creature(d, 430, 800, t, "fox", scale=0.85, face=1, moving=True)
draw_prop(d, 590, 800, t, "chest", scale=0.8, state=True)
```

The character helper has a stable identity and deterministic textured block
shading. Most quadruped and upright types support optional moving-leg gait;
flying types also support ambient wing or tentacle motion. Character actions
like jumping, carrying objects, or falling still use the calling story's
position/pose choreography. Set `awake=False` to freeze idle wing effects where
supported. Set prop `state=True` to open/activate compatible chest, furnace,
bucket, torch, portal, gate, or lever. Props such as ores are static.

### Character keys

`fox`, `pig`, `wolf`, `cow`, `sheep`, `chicken`, `bee`, `horse`,
`rabbit`, `llama`, `spider`, `golem`, `shambler`, `bone_guard`,
`moss_spark`, `tall_watcher`, `dragon`, `slime`, `bat`, `squid`,
`block_explorer`, `block_farmer`, `merchant`, `forest_mage`,
`armored_guard`.

### Prop/material keys

`grass_block`, `dirt_block`, `stone_block`, `sand_block`, `wood_block`,
`leaf_block`, `water_block`, `lava_block`, `ice_block`, `ore_copper`,
`ore_diamond`, `ore_gold`, `ore_iron`, `ore_emerald`, `ore_crystal`,
`gem_diamond`, `gem_gold`, `gem_iron`, `gem_emerald`, `gem_crystal`,
`chest`, `crafting_bench`, `furnace`, `torch`, `lantern`, `bed`,
`pickaxe`, `sword`, `axe`, `shovel`, `bow`, `fishing_rod`, `bucket`,
`apple`, `carrot`, `flower`, `log`, `tree`, `reeds`, `portal`,
`spark_crate`, `plank`, `gate`, `lever`.

## Test

```bash
python scripts/test_v6_character_catalog.py --out preview
```

The smoke test checks every catalog ID, both facings, active variants, non-empty
and in-bounds silhouettes and six movement samples. The optional preview creates
two labelled original character/prop sheets for review.
