# V4 review: scene variety, readable camera, and causal stories
This is an incremental test-branch extension, not a change to the production daily workflow.
 
- Nine different original environments are rendered from code (woodland, village, crystal mine, snow peak, sandstone ruins, lava forge, sky islands, haunted woods, sunken ruins). Different silhouettes, lighting, scenery, surfaces and localized atmospheric motion; no game graphics copied.
- Subject-aware 9:16 camera fits the named cast and visibly relevant object. Explicitly fails if a subject is outside the authored stage; use deliberate detail shots rather than cropping required actors. 693 geometry containment checks passed in sampled cases.
- Permanent hero's same yellow body, black square-eye visor, orange scarf, cyan sword when needed. New face reactions, fixed-distance stance contacts, and explicit hand IK. Two practical object hand targets and 700 stance anchors tested.
- Nine authored seven-beat 30-second story plans. Each has a different goal, obstacle, mechanism and lesson/payoff. The gate checks timing, actual declared state changes, setup dependencies, visible focus and ending; cannot establish audience interest. Only The Last Crystal is rendered from this collection at this checkpoint, the other eight are storyboard plans, not completed videos.
- The Last Crystal: fox falls into pit, hero sacrifices his diamond into counterweight basket, real linked pulley raises fox, boulder chases them, fox finds switch under gate, hidden gem returned. Existing verified recordings and selected user Foley with human emotional reaction cues; sparse low-register original score never lifted to commercial music volume. Actual headphone comfort requires listening/feedback.
 
Private local reproduction:
```sh
PYTHONPATH=treasure-story:support:v3-production python v4-quality/test_worlds.py
PYTHONPATH=support:v3-production python v4-quality/test_motion.py
python v4-quality/story_gate.py v4-quality/story-plans.json --report v4-quality/story-gate-qa.json
PYTHONPATH=treasure-story:support:v3-production python v4-quality/crystal_choice.py --plan --out v4-quality/crystal-plan.json
PYTHONPATH=treasure-story:support:v3-production python v4-quality/crystal_choice.py --out v4-quality/crystal-silent.mp4
```
Use the separately retained private sound bank and mixer; raw user recordings/reference sheets are not included here. For repository paths set PYTHONPATH to the existing support/treasure-story modules. No new dependencies besides Pillow, ffmpeg, NumPy/SciPy for the original music stem. Preserve user-facing upload workflow and pause until subjective quality is reviewed.
