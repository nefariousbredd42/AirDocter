# AirDocter: shorts pipeline (prototype)

Turns a script file into a finished vertical short (1080x1920, 30 fps, voiceover, word-by-word captions)
plus a text file with the post title, description and hashtags. Everything runs locally and free.

## Automatic rendering on GitHub
Push a new or edited file in `scripts/` and the **Render shorts** workflow (Actions tab) renders every script.
Download the finished videos from the run's **shorts** artifact. You can also start it by hand from the Actions tab.

## Weekly cycle
Every week Claude proposes 5 new topics in the project thread. Once you approve them, Claude writes the
scripts, renders the videos, adds the scripts here, and puts the finished videos in the project files
(`airflow-channel/renders/`) so you can download them and post by hand on YouTube and TikTok.
Topics already covered are the files in `scripts/`.

## Local setup (optional)
    pip install -r requirements.txt
    # ffmpeg must be installed (macOS: brew install ffmpeg)
The Kokoro voice model (~350 MB) downloads automatically on the first run into ~/airdocter-models.

## Render
    python3 pipeline/render.py scripts/*.json --out renders
About 20 seconds per short on a laptop CPU.

## Write a new short
Copy a file in scripts/ and edit it. Each scene has:
- `scene`: an animation from pipeline/scenes.py (vent_close, blower_ducts, duct_leak, coil_frost, ac_puddle,
  condense, drain_pan, pipe_clog, big_ac_house, cycle_timeline, meters, hood_smoke, grease_filter, checklist,
  filter_pull, blower_strain, filter_arrow, calendar, closing_card, text_card)
- `say`: the narration for that scene
- `args`: optional settings (e.g. checklist items, closing tagline)
Scene length follows the narration automatically. New visuals = a new function in scenes.py.

## Voices
Default `am_michael`. Try `--voice am_adam`, `bm_george` (British) or `af_heart` and `--speed 1.1`.
Kokoro is Apache-2.0 licensed, so commercial use is allowed.

## Rule
Read every script before it is rendered and posted. Kitchen ventilation content stays at public safety and
cleaning level only (no sizing, products, or employer know-how).

## Free calculators site (`site/`)
Plain HTML/JS, no build step. Published to https://nefariousbredd42.github.io/airdocter/ by
`.github/workflows/pages.yml` on every push to `main` that touches `site/`.

| Video | Tool |
|---|---|
| 01 Closing vents | `tools/closing-vents/` |
| 02 AC drips water | `tools/ac-water/` |
| 03 Bigger AC | `tools/ac-size/` |
| 04 Kitchen hood filters (home only) | `tools/hood-filter/` |
| 05 Change your filter | `tools/air-filter/` |

- **Settings live in `site/assets/config.js`:** YouTube channel link, each tool's Short link (shows a "Watch" button),
  and the Amazon Associates tag (turns on the shop links and the affiliate disclosure). Empty values stay hidden.
- **Video descriptions link to their tool:** add `"tool": "<folder name>"` under `"post"` in a script, and
  `render.py` adds a "Free calculator:" line to the posting text. Change `SITE_URL` in `render.py` if you buy a domain.
- **New tool:** copy a folder in `site/tools/`, edit it, and add a card to `site/index.html`.
- Test locally: `python3 -m http.server -d site` then open http://localhost:8000.
- Kitchen tools stay at home cleaning and safety level: no commercial sizing, CFM rules or product picks.
