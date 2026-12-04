# Night Stories — daily run book

Animated true survival stories, ~60–110 s, 1080×1920, English, published every day as an
Instagram Reel and a YouTube Short. Everything is drawn by code (pycairo); narration is Kokoro
(free, Apache-2.0, runs locally). Owner: Javid. He chose **fully automatic publishing**.

## Daily run (do all steps, in order)

1. `./setup.sh` (installs deps, downloads the Kokoro model into `models/`).
2. Read `state.json` → `next_index`; take `plan.json.episodes[next_index]`.
   If `next_index` ≥ length of the plan: publish nothing, report that the plan is finished.
3. **Facts.** Web-search the story (≥ 3 independent sources, prefer Wikipedia + major outlets).
   Only state what at least one reliable source supports. No invented quotes: a quote must be
   in a source. Deaths, cannibalism, injuries: plain and brief, no gore. Put the URLs in the
   episode's `sources`.
4. **Script.** If `episodes/<id>.json` already exists (prepared and approved earlier), start from
   it instead of writing a new one; all later checks, the review and publishing still apply.
   Otherwise write `episodes/<id>.json` (schema below). Part 1 ends on the plan's cliffhanger
   and `end_pill: "PART 2 TOMORROW"`; part 2 opens with one line recapping part 1 and ends with
   the outcome, `end_pill: "FOLLOW FOR MORE"`. 150–260 spoken words, 6–12 scenes, 1–3 lines each.
   Numbers the narrator says are spelled out in `say` and shown as digits in `show`.
5. **Environment.** If the episode's `env` is not in `engine/envs/__init__.py`, write a new
   module in `engine/envs/` modelled on `sea.py` (same class interface: `__init__(scene, dur)`,
   `ambience()`, `draw(ctx, t)`), register it, and reuse `engine/rig.py` characters.
   Style rules: one detailed world per story (layers, textures: rocks, cracks, grain), muted
   palette, 4–5 px dark outlines, everything moves a little (water, light, dust, snow, breathing),
   camera slowly zooms/pans, characters act with the rig cycles (walk, bail, radio, reach, sit,
   slump, lie, wave, idle) — add a new cycle to `rig.py` if the story needs one (dig, crawl, climb…).
   Characters stay in the middle third of the frame; captions sit at y≈1560 (below the action),
   keep them clear of the action.
5b. **Show what is said.** Every line that names an object, action, place, number or method must
   have a matching visual in the same scene, timed to that line:
   - objects → `props` (sea: `bucket` with `fill`, `jug`, `icebox`, `fish`, `turtle`, `bird`; add new
     prop kinds to the env's `_prop()` when needed);
   - actions → an actor action (`drink`, `reach`, `bail`, `radio`, …; add new cycles to `rig.py`);
   - "what is this / how much" → `callouts` (yellow label + dashed leader to a prop's `label`),
     e.g. `{"label": "bucket", "text": "CATCHING RAIN", "t": [0.5, 3.4]}`; numbers and distances
     as callouts or on-screen counters;
   - weather mentioned (rain, wind, sun) → env params (`rain: true`, `time: "overcast"`…).
   - **cutaways**: when a line is about one object or method (the bucket they caught rain in, a
     note, a knife, a radio, food), cut to a close-up of it for that line with `cuts`:
     `{"line": 0, "detail": {"prop": "bucket", "surface": "deck|wood|table|floor|sand|rock|snow|metal",
     "bg": "sea_day|sea_overcast|sea_night|storm|cave|snow|jungle|desert|indoor", "fill": [0, 1],
     "rain": true, "text": "CATCHING RAIN", "scale": 3.4}}` (or `"t": [a, b]` seconds instead of
     `line`). Use 2–4 cutaways per episode; new objects → add a kind to `_prop()` in `envs/sea.py`
     (it is shared by `envs/detail.py`), drawn around 100 px tall at scale 1, base at y=-132.
   If the sources say HOW something was done (what they stored water in, what tool), draw exactly
   that. If the sources do not say, draw a neutral generic version and do not let the narration
   claim details that are not in the sources. Sitting poses (`sit`, `slump`, `drink`) draw their
   own crate. Example: `episodes/_demo-details.json` (not a real episode; never publish it).
6. **Look before rendering.** `python3 -m engine.build episodes/<id>.json --stills` writes one
   frame per scene to `out/<id>/sNN_*.png`. Open them (Read). Fix anything clipped, overlapping,
   floating, broken poses, unreadable captions. Repeat until every frame is clean.
6a. **Physics check.** The build measures every pose of every character over the whole scene
   (`engine/fit.py`) and shifts characters so they stay on the walkable area, out of solid
   objects and apart from each other; it prints `[fit] …` lines. A line saying "still overlap"
   or "below the floor" is a defect: fix the scene (fewer actors, different x, wide shot, other
   pose) and build again until no such line remains. New environments must define their walkable
   area and solid objects and call `fit_actors` the way `Sea.__init__` does; new poses must keep
   `pose_extents(...)[3]` (lowest point) ≤ 12 px, except deliberate over-the-side actions marked
   `overboard=True`. Intended contact between two characters (pushing, carrying, helping up) is
   marked with `"touch": true` on the actor; nothing else may overlap.
6b. **Quality bar (Javid: "every video must be this detailed and beautiful").** Before the full
   render, open `reference/*.jpg` (the approved look) next to your stills and check every item.
   Do not publish until all pass; if a new environment looks flatter or emptier than the
   references, improve it before rendering — taking longer is fine, publishing something
   weaker is not.
   - [ ] Every scene has a recognisable, layered world (sky/background, midground, surface with
         texture) — no flat empty backgrounds; same palette family and outline weight as reference.
   - [ ] Something moves in every shot (water, rain, snow, dust, light, flames, breathing).
   - [ ] Characters act out the line (not standing idle while the narration describes action);
         nobody floats, clips through objects or leaves the frame.
   - [ ] Every object, action, number or method the narrator names is on screen while it is said
         (props / callouts / counters / cutaways, see 5b).
   - [ ] At least 2 cutaway close-ups and at least 2 callouts per episode; at least one chapter pill.
   - [ ] Shot variety: wide and close shots alternate; no two consecutive scenes look the same.
   - [ ] Captions readable and clear of faces, props and callouts; hook on screen in the first 2 s.
   - [ ] Any new environment or prop added today is as detailed as the sea and the turtle/bucket
         references (outlines, shading, texture lines, small animated details).
7. **Render.** `python3 -m engine.build episodes/<id>.json` → `out/<id>/<id>.mp4`, `cover.jpg`,
   `meta.json`. Check duration 30–150 s and that the file is < 95 MB.
7b. **Independent review (reviewer agent).** `python3 -m engine.review episodes/<id>.json` makes
   contact sheets of the final video and `report.json` in `out/<id>/review/`. Then start a
   separate reviewer with the Agent tool (`subagent_type: "general-purpose"`, run in foreground)
   with this prompt: *"Follow the brief in review/REVIEWER.md exactly. Episode id: <id>. Repo root:
   <abs path>. Review material: out/<id>/review/. Open images with Read, check facts with WebFetch.
   Reply only in the brief's format."* Do not tell the reviewer what you think is right or wrong.
   - `VERDICT: PASS` → continue to step 8.
   - `VERDICT: FAIL` → fix every failed item (script, facts, scenes, engine), re-render (step 7),
     re-run `engine.review`, and start a NEW reviewer (a fresh one, not the previous one). Up to 3 rounds.
   - Still FAIL after 3 rounds → do not publish. Commit the work in progress, leave `next_index`
     unchanged, and report the remaining failed items to Javid.
   If the Agent tool is not available in the session, do the review yourself as a separate pass,
   strictly following `review/REVIEWER.md`, and say so in the final report.
   Save the reviewer's last reply to `out/<id>/review/verdict.txt` and copy it to `reviews/<id>.txt`
   (committed), so Javid can read every verdict.
8. Copy to `videos/<id>.mp4` and `videos/<id>.jpg`, commit (`episodes/`, `videos/`, any engine
   changes) and push to `main`. Public URLs:
   `https://raw.githubusercontent.com/JavidOmarov/night-stories/main/videos/<id>.mp4` (and `.jpg`).
9. **Publish** (Windsor.ai tools):
   - Instagram: `execute_action` connector `instagram`, action `create_video_post`, params
     `video_url`, `cover_url` (the .jpg), `caption` (episode caption), `share_to_feed: true`,
     `is_ai_generated: true`.
   - YouTube: `execute_action` connector `youtube`, action `upload_video`, params `video_url`,
     `title` (≤ 100 chars, contains `#shorts`), `description` (caption + sources), `tags`,
     `category_id: "24"`, `made_for_kids: false`, `privacy_status: "public"`.
   Accounts: find them with `get_connectors` (YouTube channel = Curious Edge, account 152805).
   If Instagram is not connected in Windsor yet, skip it and add the id to `pending_instagram`.
   Once Instagram is connected, also publish the OLDEST id in `pending_instagram` (at most one
   backlog episode per run, before today's) and remove it from the list.
   If a platform call fails, retry once; if it still fails, add the id to that platform's pending
   list (`pending_instagram` / `pending_youtube`) and report the error. Never upload the same
   episode twice to one platform: check `published` first.
10. Update `state.json`: append `{id, date, instagram_media_id, youtube_video_id}` to `published`,
    increment `next_index`. Commit and push.
11. Final message: episode id, both links/ids, anything that went wrong.

Never publish an episode whose facts were not checked in step 3, whose stills were not looked at,
or that has not received `VERDICT: PASS` from a reviewer (step 7b). Javid's full list of
requirements is `REQUIREMENTS.md`; when he asks for something new, add it there.

## Episode schema (`episodes/<id>.json`)

```json
{
  "id": "alvarenga-p1",
  "title": "438 Days Lost at Sea (Part 1) #shorts",
  "caption": "2–3 sentences + 'Part 2 tomorrow' + 4–6 hashtags",
  "tags": ["survival", "true story"],
  "hook": ["438 DAYS", "LOST AT SEA"],
  "end_pill": "PART 2 TOMORROW",
  "voice": "am_michael", "speed": 0.92,
  "sources": ["https://…"],
  "scenes": [
    {
      "env": "sea", "time": "night|storm|day|dusk|overcast", "shot": "wide|close", "rain": false,
      "chapter": "THE STORM",            // optional pill at scene start
      "zoom": [1.0, 1.08],               // camera zoom over the scene
      "lamp": true, "drift": 6,           // env-specific extras
      "deck_water": [t_start, t_end, level],
      "props": [{"kind": "bucket", "x": 120, "fill": [0.2, 4.5], "label": "bucket"}],
      "callouts": [{"label": "bucket", "text": "CATCHING RAIN", "t": [0.5, 3.4], "side": -1}],
      "lightning": [0.9, 5.2],
      "cuts": [{"line": 0, "detail": {"prop": "bucket", "surface": "deck", "bg": "sea_overcast",
                "fill": [0, 1], "rain": true, "text": "CATCHING RAIN"}}],
      "actors": [{"who": "jose|ezequiel|rescuer|generic", "x": -80, "flip": false,
                  "actions": [[0, "walk", 150], [2.4, "bail"]]}],
      "lines": [{"say": "Four hundred thirty-eight days, lost at sea.", "hook": true},
                {"say": "November seventeenth, twenty twelve.", "show": "November 17, 2012."},
                "Plain line, shown as spoken."],
      "red": ["words", "to", "highlight"],
      "tail": 0
    }
  ]
}
```
Outfits for new people: add an entry to `OUTFITS` in `engine/rig.py`.
