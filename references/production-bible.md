# Production bible

## Visual identity
Working name: ASP Motion Lab. Design 3–5 recognizable heroes whose silhouettes differ (diamond mask, rounded-square mask, tiny orb companion), with single accent colors, scarves, gloved hands or other consistent marks. Keep clear silhouettes: no tiny faces needed. Original pixel-art world with 3 depth planes: quiet background ruins/trees, main tile grid, foreground grass/particles. Separate character vector-like motion from chunky tiles; no copied commercial textures. Avoid excess neon glare. Preserve one controlled palette per scene. Keep main action within central mobile-safe area: y 80–540 of a 360x640 canvas; avoid bottom 90 pixels and right edge UI. The starter's stage is 360x640 logical, rendered at 720x1280.

## Story beats
- 0–1.5s: visible anomaly or immediate goal.
- 1.5–6s: establish a simple rule of the world with the character's action.
- 6–16s: complication; let the viewer anticipate a different result.
- 16–26s: bigger obstacle or unexpected response.
- Last 2–4s: payoff, brief reaction, or deliberate loop. No mandatory subscribe text.
For a 10–15 minute film use chapters, not a stretched 35-second short. Establish each new location via movement, preserve character and prop continuity across scene boundaries, render each scene separately and concatenate to keep memory bounded.

## Choreography
Use body mechanics: torso center of mass shifts before feet move; plant a stance foot, swing the free foot; crouch before launching; use ballistic arcs, landing compression, follow-through, and a held reaction rather than constant flailing. Arms bend at elbows; hand follows the prop on contact. Keep stable limb lengths in advanced rigs. Recoil visibly after impact; avoid teleporting characters/props unless a story-specific effect establishes why. Prop gets its own track, with explicit contact, release and bounces. Show curiosity via head pitch, surprise via shoulders/step back; awkwardness via asymmetrical posture; victory via open chest and raised arm. Motion cycles should show no foot sliding; choose speeds matched to stride and ground.

## Camera
Lock side-view orientation. Lead subject 10–20% in direction of movement. Pan smoothly; avoid cutting within an action unless cut reveals meaningful new information. Use occasional wider establishing shot and close reaction. Vertical levels can be framed through controlled y-track. Background parallax slower than foreground. Do not shake everything; short impact emphasis only.

## Sound
No voice by default. Create or use licensed background music; procedural original motif is acceptable, not a commercial track. Distinct short cues for footfall, rebound, jump, capture, reveal, comic failure. Match cue to contact frame +/- 1 frame. Keep music under effects, avoid clicks/clipping, fade only the music bed at boundaries, check actual audio. Do not claim a sound mix was heard if only waveform or metadata was inspected.

## Build in milestones
1. Original cast and environment (consistent across shots).
2. Walking/run/idle/jump/crouch + object pickup/throw; test feet and hands.
3. Camera following + prop movement and contact.
4. One complete 30–45s short with clear hook and payoff.
5. Reuse keyframe templates and create different stories; add true collisions, inverse kinematics and action library as needed. A single demonstration is not proof that all motion or long-film features work.
