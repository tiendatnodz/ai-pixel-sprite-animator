---
name: ai-pixel-sprite-animator
description: Create transparent, engine-ready pixel-art sprite atlases from one AI-generated or user-supplied image. Requires an upfront 8/16/32-bit style choice and Playwright browser QA with screenshots before delivery.
---

# AI Pixel Sprite Animator · v5

Turn a single pixel-art character image into a transparent 2D sprite atlas with a GIF preview, JSON metadata, and offline visual inspection. The Pillow CLI works locally; generated assets are not uploaded.

## Mandatory user decisions and QA gates

### Gate 1 — Ask about the pixel-art era before creating an asset

Before generating or transforming source art for a new asset, **ask the user which bit-style they want**. Use the agent's `ask_user` UI with these choices plus custom input:

- **8-bit** — very compact palette, chunky clusters, high-contrast/simple shading.
- **16-bit** — balanced palette and detail; the default recommendation, but do not silently choose it.
- **32-bit** — finer clusters, more colors and nuanced shading while retaining pixel-art edges.
- **Custom** — let the user specify a different era, palette cap, or pixel density.

Wait for the answer before image generation or CLI processing. If the user has already specified a bit-style for this exact asset in the current request, confirm/record that selection instead of asking redundantly. In all cases, do not infer it from an earlier, unrelated asset. Explain when relevant that “8/16/32-bit” describes the **visual style**, not the PNG's storage format or literal color channel depth.

Suggested ask-user question: **“Bạn muốn asset theo phong cách mấy bit?”** Use predefined options for 8-bit, 16-bit, 32-bit, and custom.

### Gate 2 — Playwright visual QA is required before delivery

After building an atlas, use the bundled Playwright inspector script to load the real PNG in Chromium, inspect several phases of every row, and save screenshots. Then open those screenshots in an image viewer and visually review them. Do not ship based only on a passing CLI or unit test.

```bash
python -m pip install -r requirements-dev.txt
python -m playwright install chromium
python scripts/inspect_atlas_playwright.py \
  --sheet build/character.png --meta build/character.json \
  --out-dir build/playwright-inspection
```

Check every row and sampled phase for: disconnected/cut body parts, accidental transparent holes, clipped fins/tails, blank cells, a loop that appears static, inconsistent palette/transparency, and poor silhouette readability at native scale. If any issue is visible, correct the source/animation settings and regenerate; rerun Playwright and visually review the new screenshots. Attach or mention the report/screenshots when useful. The script's automated checks catch empty/clipped frames and identical sampled phases; human visual review remains mandatory.

## Agent workflow

1. Ask/confirm the bit-style using Gate 1.
2. **Use user-supplied art when present.** Otherwise, generate one source image before running the CLI. Ask for one isolated, centered subject on a flat background (white or magenta), crisp pixel clusters, no shadow, no scenery, no text, and safe margins. Specify camera angle and facing direction.
3. Inspect that the full silhouette is visible and readable at the target size. Fix/regenerate the source before atlas creation if it is unclear.
4. Build the atlas with deliberate frame size, palette, row count, and only relevant animation modes.
5. Complete mandatory Playwright visual QA in Gate 2. Fix and re-run on any failure.
6. Deliver the requested static sprite (if relevant), atlas, animated preview, metadata, and inspection results. State frame dimensions and row mapping. Never claim that a GIF is animated without checking its frame count.

## Source-art prompt checklist

- One centered subject, whole silhouette visible, generous transparent-safe margin.
- Explicit view (top-down, side view, isometric) and facing direction.
- Match the selected 8/16/32-bit visual target with intentional pixel clusters and limited palette—not smooth vector art.
- Uniform background if extracting transparency; no cast shadow, glow, text, border, or background props.
- No labels, UI, or extra characters.

## Install and run

Runtime:

```bash
python -m pip install -r requirements.txt
python scripts/make_sprite_sheet.py raw.png \
  --out build/swim.png --size 64 --frames 16 --mode swim \
  --colors 24 --outline --gif build/swim.gif \
  --meta build/swim.json --inspector build/inspect.html
```

Multi-state atlas:

```bash
python scripts/make_sprite_sheet.py raw.png \
  --out build/character.png --size 64 --frames 12 \
  --atlas idle,swim,attack,hit,death --colors 24 --outline \
  --meta build/character.json --gif build/preview.gif \
  --inspector build/inspect.html
```

Developer/QA tools:

```bash
python -m pip install -r requirements-dev.txt
python -m playwright install chromium
python -m unittest discover -s tests -v
python scripts/inspect_atlas_playwright.py --sheet build/character.png --meta build/character.json
```

`preview.html` and the generated `--inspector` HTML are self-contained and work offline. Playwright QA is still required: open the generated screenshots and look at the sprite, not just the HTML controls.

## Animation modes

- `swim`: coherent full-body horizontal wave with a stronger posterior/tail follow-through, gentle heading rock, and small glide/bob; for a vertically oriented top-down swimmer.
- `idle`: subtle breathing/bob.
- `float`: slower hover/bob.
- `walk`: rhythmic bob and sway.
- `attack`: wind-up, forward lunge, impact brightness, recovery.
- `hit`: short shake and red flash.
- `death`: deterministic fade and pixel dissolve.

Modes are procedural transforms of one view. They do **not** invent alternate poses, articulated limbs, or new facing directions. For those, generate additional source poses or hand-authored frames.

## CLI options

| Option | Description |
|---|---|
| `input` | Source PNG, WebP, or JPEG; transparent PNG is supported. |
| `--out` | RGBA sprite atlas PNG (default `sprite_sheet.png`). |
| `--size` | Square frame size, 16–1024 px (default 64). |
| `--frames` | Frames in each row, 1–256 (default 16). |
| `--mode` | One of `idle, swim, walk, float, attack, hit, death`. |
| `--atlas` | Comma-separated animation rows; overrides `--mode`. |
| `--colors` | Quantize to 1–256 colors; `0` preserves RGB. Default 32. |
| `--outline` | Add a one-pixel, four-connected dark outline. |
| `--tolerance` | Edge-background tolerance for solid-background removal (default 36). |
| `--submerge` | Add a cool underwater tint. |
| `--gif` | Transparent animated GIF preview of the first row. |
| `--fps` | Preview frame rate, 1–60 (default 12). |
| `--meta` | Write JSON with frame size, row mapping, loop flags, and sheet filename. |
| `--inspector` | Write standalone HTML atlas inspector. |
| `--version` | Print CLI version. |

Playwright inspector options:

| Option | Description |
|---|---|
| `--sheet` | Required atlas PNG. |
| `--size` | Frame size; inferred from `--meta`, else defaults to 64. |
| `--meta` | Optional JSON metadata for row names and frame size. |
| `--preview` | Inspector HTML path (defaults to repository `preview.html`). |
| `--out-dir` | Screenshot and report directory. |
| `--samples` | Animation phases per row to capture (1–16, default 4). |
| `--headed` | Show Chromium while inspecting. |

## Output and engine notes

- Atlas layout is row-major: frame `i` in animation row `r` begins at `(i × frameWidth, r × frameHeight)` from the top-left.
- PNG uses RGBA transparency and nearest-neighbor pixel operations. The selected “bit-style” affects the art/palette target, not the PNG container's storage depth.
- GIF uses a shared palette and explicit transparent index; it is for preview, not the game source of truth.
- Metadata uses zero-based rows; `attack`, `hit`, and `death` are marked non-looping suggestions.
- Keep PNG and JSON together; metadata stores the sheet basename.

## Known limitations

Background removal assumes a mostly uniform color touching the image edge. It uses connected flood fill so matching interior colors survive. Gradients, shadows, glows, multiple subjects, and detailed scenes should be pre-masked in an image editor. Procedural animation preserves the original pose and is best for small motion, not anatomically accurate rigging. Playwright screenshots help find rendering defects but do not judge artistic quality on their own.
