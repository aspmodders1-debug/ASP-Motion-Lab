# ASP Motion Lab
Original API-free 2D/2.5D stick-figure animation engine, made for short vertical stories. The current automatic renderer draws original procedural tile environments, rig poses, tracked props, camera movement and particles. It is a starter, not an autonomous prompt-to-video generator. It does not contain external footage or credentials.

## Mobile workflow
Give Himi your story/prompt, which can be translated to a timed JSON plan and original motion code. Commit the JSON (under assets/) or new renderer work and use Actions → Make Video → Run workflow with your JSON path. Download the artifact after it succeeds. The legacy workflow is manual; automatic episodes use New Video and Daily 3 Videos. Public repository contents and public job logs/artifacts are visible; do not put private stories, secrets or copyrighted files here.

## Local render
Python 3, Pillow, NumPy, FFmpeg and FFprobe. Install only dependencies, no external AI service.
```
python -m pip install -r requirements.txt
python scripts/render.py assets/runaway-spark.json --output output/demo.mp4 --fps 24
```
For a fast preview add --scale 1 --preview-seconds 5.
See SKILL.md and references/ for plan schema and quality checklist. This starter has keyframed movement, not general physics; advanced rig/contact and automatic storyline logic remain development goals.

## One More! (original silent short)
The Make Video workflow now defaults to this 28-second original comedy. Select keyframe for a custom JSON story. Local: `python scripts/one_more.py --output output/one-more.mp4 --fps 30`.

## Automatic New Video (no prompt)
Open Actions > New Video > Run workflow. No inputs, API key or Claude are needed. The V3 automatic library is described below. Older V1/V2 stories remain selectable by explicit mode. A seed reproduces a particular generated episode. The workflow encodes 720x1280 at 30 FPS. See V3 sound bank instructions below. Download the artifact's MP4 and Story.json. It is a procedural system, not unlimited open-ended AI; patterns may recur over time and subjective entertainment requires review. No automatic posting.

## V2: original block worlds and daily 3-video production
The generator now uses 15 procedural voxel-inspired worlds (original block textures, foliage, terrain and structures), a fifth continuous side-scrolling adventure story family with moving camera and bridge/spring obstacle, 30–50-second output validation, and an optional foot-plant rig. No commercial Minecraft assets or AI keys. The current library still uses a finite number of authored mechanics and seeded story variants, rather than infinite distinct fully authored plots.

**Daily 3 Videos**: automatically starts each day at 06:40 India time (01:10 UTC; actual starts can be delayed by GitHub). Three parallel jobs select different story families, different world indices and unique deterministic seeds. Each artifact contains a video, story manifest and validated technical report. No automatic social publishing. Runs can also be started manually from Actions > Daily 3 Videos > Run workflow. New Video still makes one video on demand.

## V3: 10 new mechanical story families
Automatic production now selects from magnet, conveyor, crane, balloon, water,
mirror, bridge, plant, gate and boulder stories. Each has five complication
states and five visual payoff sequences. This is **50 mechanic/complication
combinations**, **250 mechanic/complication/payoff combinations**, and
**3,750 combinations when the 15 world profiles are included**; these are not
250 independently authored plots. Prior V2 families remain available via
explicit `--mode`. The default selection is deterministic: each consecutive
250 daily episodes covers 250 combinations, and a full 3,750-episode cycle
covers the full combination grid once. Manual and daily streams are separately
sequenced; avoid claiming global uniqueness across both streams. Seeds change
visual details, but recognizable patterns will recur. Tests sample every
combination and verify the sequence. Quality still requires human viewing.

The daily workflow runs at 06:40 IST, 3 parallel videos, no AI APIs, with
30–50 second portrait MP4 output at 30 FPS. The update does not trigger an
extra daily batch on push. New Video still supports one-click manual renders.
V3 ships without newly generated music/sounds; it provides scene-timed SFX cues
in Story.json and mixes reusable authorized WAV effects if supplied in
`assets/sfx/`. Without those recordings the video is silent.

### V3.1: sound effects restored without AI APIs
Daily and on-demand videos now use a bundled 15-clip bank of existing CC0
nonmusical sound effects. Actual actor travel generates step timing; object
events add impacts, water, switches, magic/growth and payoff cues. FFmpeg
mixes these existing clips without generating a soundtrack. The workflow
requires AAC audio, and the manifest retains every time-coded cue.
See assets/sfx/README.md for sources and individual-sound license provenance.

## V4: layered chamber adventures + multi-world speedruns
The default one-click and daily workflows now run `scripts/v4_adventure.py`.
Seven action stages per video, native 720×1280 with 30 fps, 15 original
biome palettes, 10 original creature silhouettes, block-textured props, tools,
chests, workshop, traps, portal, vehicle, climbing, bridge and other authored
mechanics. The accepted Crystal Vault rig and textured chamber design inform
the new chamber stages. Compact progress icons show stage completion.
The reference art is design inspiration only; no Minecraft textures,
logos, commercial characters or uploaded reference sound files are bundled.

There are 10 story families, 5 twist-stage choices, 5 visually distinct ending
sequences and 15 starting world profiles: 250 story combinations, 3750 full
combination IDs per sequence. Separate daily and manual sequences; motifs can
recur, and these are not individually authored independent scripts. Each film
visits seven distinct worlds. Automatic outputs use matching recorded Foley,
environment ambience and occasional expressive voice reactions, with no
background music and no AI API. See assets/V4-SFX-LICENSE.md and the archive
provenance. V3 remains available locally as an older renderer. Visual quality
and viewer retention still require review.
