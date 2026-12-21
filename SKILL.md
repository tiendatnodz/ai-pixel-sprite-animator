---
name: ai-pixel-sprite-animator
description: Create clean, transparent, engine-ready pixel-art spritesheets from a single AI-generated or user-supplied image. Includes edge-connected background removal, palette control, safe pixel outlines, coherent animation modes, GIF previews, JSON metadata, and an offline inspector.
---

# AI Pixel Sprite Animator · v4

Turn a single pixel-art character image into a compact, transparent 2D sprite atlas. The bundled Pillow CLI works offline after installation and does not upload source images.

## Agent workflow

1. **Use the user's supplied art when present.** Otherwise, generate one source image before running the CLI. Ask for one isolated, centered subject on a flat solid background (white or magenta), transparent-safe silhouette, crisp pixel clusters, no shadow, no scenery, no text, and comfortable margins. Specify the intended camera angle and facing direction.
2. **Inspect the source.** Confirm the full subject is visible, the background is uniform, the silhouette reads at the target size, and limbs/fins are not fused. Regenerate or fix the source before making an atlas if the silhouette is unclear.
3. **Build the asset.** Prefer frame sizes of 32, 48, 64, or 96 px; 12–16 frames for looping movement; a small deliberate palette (16–32 colors); and transparent output. Choose modes that make sense for the character, not every mode by default.
4. **Inspect the result.** Check the PNG sheet at native scale and enlarged nearest-neighbor scale; play the GIF; check all animation rows, transparency, frame edges, and metadata. If the motion looks torn, static, or clipped, tune the animation/source rather than shipping it.
5. **Deliver clearly.** Provide the static sprite (if requested), atlas, GIF preview, and JSON metadata. State frame dimensions, rows, and animation names. Never claim a GIF is animated without verifying it has multiple frames.

## Source-art prompt checklist

- Single subject, centered, whole silhouette visible; generous padding.
- Explicit view (top-down, side view, isometric) and direction (e.g. nose up).
- Pixel-art style with intentional clusters and limited palette—not smooth vector art.
- Uniform background if transparency must be extracted; no ground shadow, glow, or background props.
- No labels, UI, frame border, or extra characters.

## Install and run

```bash
python -m pip install -r requirements.txt
python scripts/make_sprite_sheet.py raw.png \
  --out build/swim.png --size 64 --frames 16 --mode swim \
  --colors 24 --outline --gif build/swim.gif \
  --meta build/swim.json --inspector build/inspect.html
```

Build a multi-row atlas:

```bash
python scripts/make_sprite_sheet.py raw.png \
  --out build/character.png --size 64 --frames 12 \
  --atlas idle,swim,attack,hit,death --colors 24 --outline \
  --meta build/character.json --gif build/preview.gif \
  --inspector build/inspect.html
```

Open `preview.html` locally to inspect any sheet. Or use the generated `--inspector` HTML, which is self-contained and has no network dependencies.

## Animation modes

- `swim`: coherent full-body horizontal wave with a stronger posterior/tail follow-through, gentle heading rock, and small glide/bob; designed for a vertically oriented top-down swimmer.
- `idle`: subtle breathing/bob.
- `float`: slower hover/bob.
- `walk`: rhythmic bob and sway.
- `attack`: wind-up, forward lunge, impact brightness, recovery.
- `hit`: short shake and red flash.
- `death`: deterministic fade and pixel dissolve.

Modes are procedural transforms of one view. They do **not** invent alternate poses, articulated limbs, or new facing directions. For those, generate additional source poses or use hand-authored frames.

## CLI options

| Option | Description |
|---|---|
| `input` | Source PNG, WebP, or JPEG; transparent PNG is supported. |
| `--out` | RGBA sprite atlas PNG (default `sprite_sheet.png`). |
| `--size` | Square frame size, 16–1024 px (default 64). |
| `--frames` | Frames in each row, 1–256 (default 16). |
| `--mode` | One of `idle, swim, walk, float, attack, hit, death`. |
| `--atlas` | Comma-separated mode rows; overrides `--mode`. |
| `--colors` | Quantize to 1–256 colors; `0` preserves RGB. Default 32. |
| `--outline` | Add a one-pixel, four-connected dark outline. |
| `--tolerance` | Edge-background tolerance for solid-background removal (default 36). |
| `--submerge` | Add a cool underwater tint. |
| `--gif` | Transparent animated GIF preview of the first row. |
| `--fps` | Preview frame rate, 1–60 (default 12). |
| `--meta` | Write JSON with frame size, row mapping, loop flags, and sheet filename. |
| `--inspector` | Write standalone HTML atlas inspector. |
| `--version` | Print CLI version. |

## Output and engine notes

- Atlas layout is row-major: frame `i` in animation row `r` begins at `(i × frameWidth, r × frameHeight)` from the top-left.
- PNG frames use RGBA transparency and nearest-neighbor pixel operations.
- The GIF uses a shared palette and explicit transparent index; GIF is for preview, not as the game source of truth.
- Metadata uses zero-based animation rows. Non-looping suggestions are set for `attack`, `hit`, and `death`.
- Keep the PNG and JSON together; the metadata `sheet` field stores the PNG basename.

## Known limitations

Background removal assumes a mostly uniform color that touches the image edge. It uses a connected flood fill so matching interior colors survive. Complex gradients, shadows, semi-transparent glows, multiple subjects, and detailed backgrounds should be pre-masked in an image editor. Procedural animation preserves the original pose and is best for small idle/swim motion, not anatomically accurate rigging.
