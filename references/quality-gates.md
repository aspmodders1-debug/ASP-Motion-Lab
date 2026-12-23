# Quality gates

Before handover:
- Verify ffprobe dimensions, duration, actual decoded frame count, FPS, H.264 yuv420p and audio stream. Check for corrupt frames with ffmpeg -v error -i file.mp4 -f null -.
- Extract every 0.5 s and extra frames just before/on/after key actions; inspect real images. Use scene-difference and motion checks as aids, not as proof of subjective quality. Compare opening and ending when a seamless loop is claimed. If motion looks static, broken or mechanically repetitive, redesign and rerender.
- Visually verify character identity/head/color, foot-ground contact, pose arcs, props attached/released, no floating items for unmotivated reasons, and action remains inside mobile-safe frame. Check any contact with another character on consecutive frames. Reject obvious popping, discontinuities, cropped limbs or sudden scaling.
- Watch without reading premise. Is desire, obstacle, escalation and payoff understandable? If not, improve staging. A viewer should not need a narrator to explain the scene. Do not call demo production-ready just because it plays.
- Inspect audio stream, clipping and sync. Listen with playback or audio-capable tools if available, otherwise specifically state what was not listened to.
- Deliver tested MP4 and reusable source. Do not promise viral performance, realistic 3D, exact physics, unlimited zero-cost compute or guaranteed upload. Respect platform rules and licenses.
