---
name: asp-motion-lab
description: Create original dialogue-free 2D and 2.5D stick-figure animated shorts with game-world adventure, physical comedy, expressive poses, camera tracking, original sound effects and MP4 rendering without external AI APIs. Use for story planning, reference-video analysis, animation rigs, tests, or rendering finished 9:16 or 16:9 shorts.
---

# ASP Motion Lab

Produce **original, watchable animated films**, not slideshows, a sequence of unrelated pictures, or a text prompt pretending to be a rendered video. A user can give just a premise. Use your reasoning to plan and local code to render; no AI API key, paid API, free-tier AI API, cloud video generation, external asset downloads, account sign-in or posting is required. Do not introduce these without the user's explicit new request.

## Workflow
1. If a reference MP4 is supplied, inspect duration/resolution/FPS and sample frames before designing. Separate observed facts from hypotheses. See [reference analysis](references/reference-analysis.md).
2. Write a compact visual story: one clear desire, obstacle, escalation, payoff or clean loop. Default 30–45 seconds, 9:16, no speech or explanatory captions. For long films, divide into self-contained sequences with consistent cast and world continuity. Read [production bible](references/production-bible.md).
3. Build a timed storyboard with specific visible gestures, action/response beats and camera moves. Choose original character shapes, colors, props, game mechanics and environment. Do not copy the reference characters, pixel textures, story, music, names or logos.
4. For a runnable starting point, use [renderer manual](references/renderer.md), edit `assets/runaway-spark.json`, and run `scripts/render.py`. It is a lightweight 2D/2.5D starter, not a full physics or autonomous AI system. Extend it for new actions, effects and scenes only when needed.
5. Render locally/cloud code execution with Python + Pillow + FFmpeg; NumPy is used for local sound synthesis. Check availability first. A typical command from the skill directory:
   ```sh
   python scripts/render.py assets/runaway-spark.json --output /tmp/runaway-spark.mp4 --fps 24
   ```
   For a short render test, add `--preview-seconds 5 --scale 1`. No external network requests.
6. Inspect actual exported frames and technical output, compare to storyboard, review audio when a playback tool exists, fix defects and rerender. Use [QA checklist](references/quality-gates.md). Report unavailable checks honestly; never assert that a film is viral, production-ready, or rendered without evidence.
7. Deliver MP4, project JSON and a short plain-language summary. If the runtime cannot render, return a reproducible project rather than claiming an MP4 was made.

User defaults: fast-moving, original, language-independent shorts for a global audience; no API fees. Prefer 24 or 30 genuine frames per second, not interpolation of a slideshow. Ask before any external publication or expenditure. Do not edit an existing user's other animation projects unless requested.

## Example request
"Make a 35-second funny short about a tiny robot stealing a glowing crystal, original pixel world, no dialogue." Output an original timed plan, local-rendered video with action and sound, source JSON/code and the verified QA results. For a first trial, produce an actual 5–10 second motion test before scaling to a complete film if needed.
