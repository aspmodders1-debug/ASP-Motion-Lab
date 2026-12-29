# Make Film — ek hi pipeline, sirf GitHub par

Video AI nahi banata, **GitHub Actions banata hai**. AI ka kaam sirf story
ka JSON likhna hai, woh bhi optional hai — free Gemini/Grok API se, ya
bina AI ke built-in story library se. ChatGPT premium khatm ho jaye to bhi
film banti rahegi, kyunki saara dimag is repo ke code mein hai.

## Kaise chalaye (phone se)

1. GitHub repo → **Actions** tab → **Make Film (GitHub-only pipeline)**
2. **Run workflow** dabao
3. Story chuno (`gem-rescue`, `ball-friends`, `bridge-builder`), quality
   `high` = 1080x1920
4. Khatm hone par neeche **Artifacts** mein `film-<number>` milega —
   usmein `video.mp4`, `contact-sheet.jpg` (phone par quality check ke
   liye), `plan.json` aur QA reports hain

## AI se nayi kahani (optional, free)

Repo Settings → Secrets → Actions mein `DIRECTOR_API_KEY` naam se free
Gemini API key daalo (Google AI Studio se free milti hai). Grok ya koi
OpenAI-compatible free tier use karna ho to `DIRECTOR_API_BASE` aur
`DIRECTOR_MODEL` bhi set karo. Phir workflow mein `use_ai` on karke
`idea` likh do. Key na ho ya AI galat JSON de, to library story apne aap
chalegi — film kabhi nahi rukegi.

## Andar kya hai

- `scripts/film/actions.py` — action library: walk, run, jump, climb,
  push, pull, throw, catch, attack, block, fall, celebrate, react, idle,
  look, pickup, give. Har action parameterized hai, smooth motion,
  anticipation/follow-through, planted feet (pair fisalte nahi), haath
  prop ko chhoota hai.
- `scripts/film/plan.py` — story JSON format + validator (galat verb,
  guest character, dialogue, impossible speed — sab reject) + timeline
  compiler + cinematic camera track + built-in story library.
- `scripts/film/planner.py` — free AI sirf story JSON likhta hai.
- `scripts/film/render_film.py` — Blender renderer: voxel duniya
  (snow/meadow/cave/sunset), flat 2D Yellow Hero + Teal Friend, props,
  cinematic camera, CC0 Foley + original score, silence drop, MP4 +
  contact sheet + QA.
- `scripts/film/test_film.py` — tests, har workflow run mein chalte hain.
- `stories/*.json` — taiyaar kahaniyan, copy karke apni bana sakte ho.

## Character rule

Main pipeline mein sirf **Yellow Hero** aur **Teal Friend** hain. Guest
character (Doraemon, Motu-Patlu, Ben 10, Bheem, Shinchan, Pikachu,
Spider-Man aadi) copyright risk ki wajah se validator reject kar deta hai.

## Purane engine

V3–V8 aur haath se code ki hui Blender filmein repo mein hain par main
pipeline nahi hain. Nayi film hamesha `make-film.yml` se banao.
