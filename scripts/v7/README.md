# V7 story-driven silent animation (manual review engine)
 
A real data-only timeline, not the V5 mechanism selector: actor root movement,
pose/emotion, object ownership, named target, state change, scene focus and
material-driven Foley are executed. If a custom action is unsupported or
actor/prop contact is physically out of reach, validation rejects it. The
story's prose is a direction for the optional planner, not a substitute for
choreography. Output includes Director-Plan.json, Story.json, Story-Preview.jpg,
Sound-QA.json, QA.json and Story-Video.mp4. Human review is still necessary
for perceived expressiveness, humor, continuity, audio comfort, and retention.
 
Use GitHub Actions → Custom Story V7 → Run workflow:
- auto: **two currently authored and staged example stories**, no AI API.
- story: Hindi/English text; requires an explicitly configured free-tier
  DIRECTOR_API_KEY / DIRECTOR_MODEL and optional DIRECTOR_PROVIDER +
  DIRECTOR_ENDPOINT. No AI key, unavailable model or invalid plan is a clear
  error, not a fallback to some unrelated story.
- plan: data-only V7 JSON from the Studio optional free AI provider or
  manually authored/imported. No paid API required for rendering.
 
Story input/plan and artifacts in this PUBLIC repository are public workflow
data. Never add secrets, private stories, or private uploaded reference material.
No API keys or private user recordings are bundled. Private Studio keeps its
existing device-local encrypted vault. Optional original score is low-register
and quiet, or set music:none; no dialogue or copied music.
 
Supported 15 environment styles include city street, classic neighborhood/home,
superhero rooftop, industrial arena, original block terrain, plus the nine V4
worlds. Original artwork only; not actual Minecraft gameplay. Actor layer:
permanent Yellow Hero and 13 guest rigs. Each supports distinct facial emotion,
gaze, expressions and silent gestures; the Bheem rig is still text-based (exact
sheet missing), other pose sheets are visual references rather than assets.
 
Public Foley bank: 68 checksum-verified, licensed CC0 nonmusical practical
recordings; event-specific recorded layers for jumps/landings/footsteps, sliding/
scraping, sword clash/punch, prop/mechanical impacts and human nonverbal
reactions. No raw user audio included. Source URLs and CC0 provenance live inside
bank_v7.zip. See FOLEY-LICENSE-AND-USE.md. New sound designs are layered according
to visible actions, not arbitrary sound labels.
 
Standalone tests / render:
```
python -m pip install -r requirements.txt
python scripts/v7/test_v7.py
python scripts/v7/run_story.py --mode plan --plan-file scripts/v7/city-rescue.json --out output
```
This is a manual review workflow. It does **not** resume daily delivery or
publish to YouTube/Instagram. Reject/adjust stories before posting; numerical
geometry/effect checks cannot measure audience comprehension or entertainment.
