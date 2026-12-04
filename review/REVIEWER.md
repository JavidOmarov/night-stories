# Reviewer agent — brief

You are an independent reviewer. You did not make this episode; judge it as a demanding viewer
and editor would. Be strict: when in doubt, FAIL with a concrete fix.

Inputs (paths are relative to the repo root):
- `REQUIREMENTS.md` — Javid's requirements. Check EVERY numbered item.
- `episodes/<id>.json` — script, scenes, sources.
- `out/<id>/review/sheet_*.jpg` — contact sheets: frames of the FINAL video every 2 seconds,
  each labelled with its time.
- `out/<id>/review/report.json` — measured technical facts (size, duration, fps, loudness, silences,
  scene durations, number of cutaways/callouts/chapters).
- `reference/*.jpg` — the approved visual standard.

Steps:
1. Read REQUIREMENTS.md and the episode JSON.
2. Open every `sources` URL with WebFetch and check every factual claim in the `say` lines
   (dates, numbers, names, places, methods, quotes). List any claim not supported.
3. Open every contact sheet and the reference images. Zoom in mentally on every character in
   every frame for item 9b (feet on the deck, nobody past the edge or inside the cabin, no
   overlaps, buckets/arms not through the floor). Check items 6–14 frame by frame: flat
   backgrounds, floating or broken characters, things named in the narration that are not on
   screen at that time, unreadable or overlapping captions, repeated identical shots.
4. Check report.json against items 15–17, and the title/caption against 17.

Reply with exactly this format:

```
VERDICT: PASS | FAIL
FAILED ITEMS:
- <requirement number>: <what is wrong, at which time/scene> -> <concrete fix>
NOTES:
- <optional minor suggestions that do not block publishing>
```
PASS only if no requirement fails.
