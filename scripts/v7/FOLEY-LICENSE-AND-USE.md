# V7 practical combat / parkour Foley (public CC0 source bank)

The V7 sound engine renders a **new scene-specific recorded-effects mix**. It does not copy sounds from a reference movie/game or clone someone’s voice. The sounds themselves are actual CC0 records or practical Foley material proxies; the new arrangement and envelopes are computed from each authored event. No music is composed or included here. The optional separate score must be original or otherwise authorized, and is deliberately quiet and ducked around the actions. No API or network is needed during rendering.

## Use in renderer

Keep **v7_foley.py and bank_v7.b64 adjacent**. Both are plain-text files suitable for GitHub. Python 3 + NumPy + ffmpeg are required. The base64 is a compressed ZIP with MP3s of individually verified CC0 recordings and full provenance catalog (source URL, authors where known, original source trim, recorded effect description, original sample/checksum data, trim checksums). No user-uploaded/private clips or reference art are in it. Source downloads and rebuilding are not needed to run. See cc0_catalog.json for uncompressed human-readable attribution/provenance (its identical information is embedded in bank). Files may be redistributable because each included original recording was licensed CC0; this is not a blanket license for other recordings.

Python:
    from v7_foley import mix
    report = mix(events, duration_seconds, "output/audio.wav", "output/foley-qa.json")

CLI:
    python v7_foley.py --plan myplan.json --out audio.wav --report Foley-QA.json

Plan JSON:
    {"duration_seconds":30,"sound_cues":[
      {"time":0.5,"name":"step","material":"stone","actor":"hero","strength":0.55,"pan":-0.1},
      {"time":1.4,"name":"jump","material":"stone","actor":"hero"},
      {"time":1.8,"name":"land","material":"wood","actor":"hero","strength":0.75},
      {"time":2.2,"name":"punch","material":"body","actor":"hero","strength":0.9},
      {"time":3.0,"name":"slide","material":"stone","actor":"hero","duration":0.75,"pan":-0.3,"pan_end":0.2},
      {"time":4.2,"name":"sword_clash","actor":"hero","strength":0.8},
      {"time":5.5,"name":"fear","actor":"guest"}
    ]}

Time is actual on-screen contact, not clip start. Layer anchors include preparatory air and clothing, contact and material tail, all documented in QA. Duration specifies friction span (slide/drag), not stretching of a transient or voice. Strength [0,1], speed, pan/pan_end and gain (bounded) are optional. Don't create footstep cues at arbitrary fixed intervals: use animation's planted foot contact events. No filler bed, no indiscriminate ding, no voice unless character visibly reacts. Fear/cheer/wow/yay/yeah/surprise/laugh use real recorded expressions at the original rate, not voice synthesis. Reward is quiet physical item reveal/click; explicitly use cheer only when someone actually reacts.

Event names:
* step, jump, land, slide, drag, wall_hit, pickup require explicit material (stone, concrete, brick, rock, asphalt, wood, plank, floor, tile, gravel, dirt, grass, soil, snow, ice, metal, iron, steel). Generic unsupported name/material raises with event index by default. Some materials use disclosed, plausible recorded physical proxies (e.g. gritty scrape on concrete for stony slide).
* punch, kick, body_hit, block, parry, uppercut, slam: default target body, optional body/cloth/stone/wood/metal material. Different practical impact, clothing and air layers. wood_hit = woody-object strike.
* sword_swing (actual training sword moving in air), sword_clash (actual sword clang + metal tap), dodge, dash, roll, fly, cape, cloth.
* stone_hit, metal_hit, chain, door_creak, gate, gear, switch_real, latch, electric_spark, air_burst, branch_snap, kitten_meow, wood_shift, pickup_gem, reward and reaction names. Some old explicit names are aliases (step_stone, landing, cinematic_whoosh etc. map only to appropriate public recordings, NOT old private audio).

The mixer is deterministic; repetition cycles different recorded takes where available, and small non-vocal pitch/length changes reflect contact severity/speed. Aggregate true peak is kept below -3.5 dBTP, with no loudness normalization of quiet passages. Actual event QA tracks every recorded layer, time anchor, relative offset, license, source, rate and level. The tests validate non-silent recordings (old gate sample was zero PCM, replaced with correctly trimmed original active recording); real audio waveform; contact alignment; exact duration; strict errors for unmatched cues. Technical QA cannot establish artistic realism or earphone comfort. A human listening review of the actual final AAC against picture is still necessary.

Test:
    python test_v7_foley.py

Local source builder is build_public_bank.py. The production bank is embedded and no source fetch or original raw files are required. 
