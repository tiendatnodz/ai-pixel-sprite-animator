# AI Pixel Sprite Animator

**A local-first AI agent skill and Pillow CLI for transparent pixel-art sprite atlases—with a mandatory art-style decision and Playwright visual QA.** Turn a single character image into animation rows, an RGBA PNG sheet, GIF preview, engine-friendly JSON, and reviewable Chromium screenshots.

## v5 highlights

- **Required style decision before asset generation:** ask whether the user wants an 8-bit, 16-bit, or 32-bit visual style (or custom). Treat this as an art direction—not PNG storage depth—and wait for the answer.
- **Required Playwright inspection before delivery:** render multiple phases of every atlas row in Chromium, save screenshots/report, then visually open and inspect those screenshots for breaks, clipping, blank frames, static-looking motion, and transparency/palette defects.
- Edge-connected background flood fill preserves same-color interior details.
- Coherent bounded swim motion; no independent vertical scanline shifts.
- Shared-palette transparent GIF previews, richer JSON metadata, offline inspector, CLI validation, regression tests, and CI that installs Chromium and runs browser QA.

## Quick start

Runtime generation:

```bash
python -m pip install -r requirements.txt
python scripts/make_sprite_sheet.py raw.png \
  --out build/shark-swim.png --size 64 --frames 16 --mode swim \
  --colors 24 --outline --gif build/shark-swim.gif \
  --meta build/shark-swim.json --inspector build/inspect.html
```

Then perform the **required** browser inspection:

```bash
python -m pip install -r requirements-dev.txt
python -m playwright install chromium
python scripts/inspect_atlas_playwright.py \
  --sheet build/shark-swim.png --meta build/shark-swim.json \
  --out-dir build/playwright-inspection
```

Open all generated `*.png` screenshots and `report.json`. Passing automation is not a substitute for visual art review.

## Multi-state atlas

```bash
python scripts/make_sprite_sheet.py raw.png \
  --out build/boss.png --size 64 --frames 12 \
  --atlas idle,swim,attack,hit,death --colors 24 --outline \
  --gif build/boss-preview.gif --meta build/boss.json
python scripts/inspect_atlas_playwright.py \
  --sheet build/boss.png --meta build/boss.json \
  --out-dir build/boss-qa
```

## Output layout

- **PNG:** RGBA atlas, one animation per row.
- **GIF:** transparent animated preview of the first row.
- **JSON:** zero-based row mapping, frame size/count, FPS, loop hints.
- **HTML:** optional self-contained inspector.
- **Playwright QA:** one screenshot per sampled phase and row, plus a JSON report.

A sheet with 16 frames of 64×64 sprites and two animation rows is 1024×128. Frame `(column, row)` begins at `(column × 64, row × 64)`.

## Source image tips

Use one centered subject on a uniform background with generous margin. State camera angle and facing direction. Keep the silhouette fully inside the canvas; avoid shadows, glow, text, props, and extra characters. The tool can remove a flat, border-connected background but cannot reliably isolate a subject from a complex scene or invent new poses.

## Development

```bash
python -m pip install -r requirements-dev.txt
python -m playwright install chromium
python -m unittest discover -s tests -v
```

See [`SKILL.md`](SKILL.md) for the required `ask_user` bit-style step, detailed agent workflow, prompt checklist, Playwright review gate, CLI reference, animation modes, and limitations.
