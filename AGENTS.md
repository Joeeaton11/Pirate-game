# Expo HAS CHANGED

Read the exact versioned docs at https://docs.expo.dev/versions/v57.0.0/ before writing any code.

# 🔒 Art asset generation: one asset per image, never a grid/sheet

Locked in 2026-08-17. When writing or updating any art brief (`ART_BRIEF.md`, `TERRAIN_BRIEF.md`,
`UI_MENU_ART_BRIEF.md`, `CONVERSATION_BACKGROUNDS_BRIEF.md`, or any future one), every generation
request must ask for **exactly one asset per image** — never a multi-item grid, catalog sheet, or
collage packing several items into one canvas for later cutting. This applies regardless of how
cheap or convenient a multi-item sheet seems, and regardless of what any brief said before this
date. If a brief groups items into numbered "sheets" or batches for the user's own ordering
convenience, that's a checklist grouping only — the accompanying prompt text must still make clear
each item is its own separate image generation, not a panel in one packed canvas. This is a
standing rule, not a one-off preference — do not reintroduce grid/sheet delivery language into any
brief without the user explicitly asking for it again.

# 🔒 World art style: locked to docs/style/target_style.png

Locked in 2026-11-23 by the user. All island and world art (ground, buildings, trees, props, boats,
animals) is dense, detailed top-down pixel art matching `docs/style/target_style.png`: bright turquoise
sea with foam and submerged rocks, dark jagged coastal rocks, palms and flowering bushes everywhere,
grey cobbles, red-tiled cream buildings, heavy timber docks on pilings, sun from the upper left.
Every art brief and every generation request (Weave, Figma or an artist) uses this image as the
style reference. Do not switch the world to smooth cartoon, painterly or any other style, and do not
change or replace the target image, unless the user explicitly asks to change the locked style.
Characters' look for map sprites vs portraits is a separate decision and is not covered by this lock.

**Pixel scale (locked 2026-11-23 by the user): 6 art pixels per world unit** for everything drawn on the
map (ground, buildings, trees, props, animals, and any future pixel character sprites). Painted art is
snapped onto this grid by `tools/art/key_magenta.py` (shrunk to exactly 6 px per unit, limited palette,
hard edges, stored 3x nearest). Do not change the scale unless the user asks.

# Push every commit to GitHub (2026-12-12, user: "yes, push the rebuild to GitHub branch tortuga-rebuild")
The workspace can be reset without warning; on 12 Dec 2026 two and a half weeks of committed-but-unpushed work
was lost. Every commit on the rebuild is pushed straight away to branch `tortuga-rebuild` on the `github` remote.

# Rules restored after the 12 Dec 2026 reset (originals lost with the unpushed work)
- **Sheets allowed for new images (2026-12-02, user):** new kit/prop art may be generated as a multi-item sheet
  and cut, when the user approves it. Every Weave run still needs an Approve/Cancel question showing its cost,
  a free top-down mock-up on the map first, then ONE 11-credit test before any batch.
- **Tortuga layout is locked.** Don't move streets, buildings or the coast. Agreed exceptions, already painted
  into the ground tiles: the painted fort, the rivers, the shipyard and the Ropewalk.
- **Never use `kit_orange_tree`** (user, 12 Dec). Trees in beds/squares must sit centred in the bed they grow from.
- **Building scale must be consistent** (user, 12 Dec: "Scale is important so everything feels the same").
  Don't shrink a building sprite below the town's common scale to make it fit; fix the plot instead.
- **Ground tiles:** `plan_tiles/tile_r_c.jpg` are the live, cleaned ground (what the playtest shows);
  `tile_r_c.png` are the painted pre-clean versions, kept as the source. No separate shadow tiles on painted ground.
- **Recovered playtest files** live in `recovery/playtest_assets/` under their hashed names;
  `recovery/matched_to_repo.json` maps the ones that are re-encodings of existing repo files.

# Full playtest recovered (14 Dec 2026)
The complete playtest build (version 1797112522-84e5, the state before the 12 Dec reset) is in
`recovery/playtest_bundle/` (m.js + the four image chunks, sha256-verified), with every module's exported data
evaluated in `recovery/playtest_modules_eval.json` (tools/rebuild/evalmods.js). Buildings and props are restored
from it (tools/rebuild/regen_art.py; lost images in `assets/recovered/`). The playtest is the source of truth for
everything still to restore. Do NOT re-run tools/rebuild/tidy_props.py, swap_buildings.py or town_houses.py:
they were stop-gaps from before the recovery and would overwrite the restored layout.
