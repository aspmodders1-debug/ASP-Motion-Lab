# ASP Motion Lab — Director V8 review lane

This is a spec-first **manual/test workflow**, separate from existing V7 Studio and daily jobs. A 30s story is authored as a data-only JSON before rendering. Run Director V8 (Wordless test), leave the optional `scene_spec` blank for the demonstration, or supply a complete 30–60s V8 JSON. Public repository: never submit private information/recordings or keys. No video API required. Existing V7 Studio is not automatically switched to V8; arbitrary free-text story planning still needs a planner or manually authored JSON.

## Required input and validation
- Wordless, 9:16, 30fps; five timed story beats (0, 10%, 30%, 55%, 85%, 100%). The story's causal meaning, rather than merely its beat labels, needs human review.
- Continuous shot ranges, no shot >2.5s, mode-constrained zoom, known focus IDs, non-static authored camera keyframes; actual camera crop fit is checked.
- Original characters and world rigs from V7, new shot/physics layer. Camera tracks, punch-ins, decaying shake; 4-frame anticipation, two-frame smear, 4-frame hitstop on solid attacks, one tinted flash, jump squash/stretch, particles, grounded shadows. Native V7 scenery plus independent atmosphere/foreground accent layers; this is procedural 2D, not realistic generative 3D.
- Strict audio cues produced before frames: no human vocal reactions, recorded CC0 Foley, softly mixed original score, environment-specific low room tone, short bass accents and BGM silence before selected turns. Audio is intentionally quiet after earphone feedback; loudness and true peak measured, not a substitute for earphone listening.
- No social posting or daily automation change. Inspect the final MP4, contact sheet and JSON reports before audience release. A review-lane success is not proof of full artistic quality.

Local: `python scripts/v8/cinema_v8.py scripts/v8/Scene-Spec.json --out director-output` with Pillow, numpy and ffmpeg.
