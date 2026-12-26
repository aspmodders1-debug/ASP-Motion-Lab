# ASP Motion Lab — hybrid Blender 2.5D test

The permanent Yellow Hero is a **native flat, articulated 2D mesh rig**, in a real 3D Blender voxel dungeon with block enemies, depth, actual lights and camera. This is a 15-second wordless original combat demo; no AI API or addon, no paid renderer, no automatic posting. Existing V8 2D/Studio remains untouched.

## Mobile use
1. Open GitHub Actions → **Blender 2.5D Fight (15s)**.
2. Press **Run workflow**, select `demo` first (540×960, 8 CPU Cycles samples/denoised). Optional `high` uses 720×1280 and 16 samples; more time.
3. After all 15 true-frame chunks finish and assembly succeeds, download **Hybrid-Fight-15s** artifact and extract `video.mp4`.

The workflow downloads the pinned official Blender 4.3.2, verifies SHA256, installs it to a cache, runs background CPU Cycles and renders 450 real frames in parallel. It assembles at 30 fps with H264/AAC. Final outputs are in `output/`; intermediate chunk artifacts expire after one day. No AI key needed, existing public CC0 Foley bank and original in-house procedural soft BGM. Do not pass private stories or private recordings to public workflows.

Local full render: `blender --background --factory-startup --python-exit-code 1 --python render.py -- --engine CYCLES --denoise --samples 8 --output output`. `--preview` creates 10 key-frame stills. Some distro Blender builds lack OIDN; omit `--denoise` on those builds; official Blender is preferred. `--frames-only --start 1 --end 30` supports chunking.

The current demo has fixed choreography. The JSON camera/impact scene spec and Python pose timeline need refinement/generalization for arbitrary story input. Technical verification is not proof of professional artistic or audience quality.
