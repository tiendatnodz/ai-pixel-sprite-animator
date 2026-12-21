# AI Pixel Sprite Animator

**A local-first AI agent skill and Pillow CLI for clean, transparent pixel-art sprite atlases.** Convert one static character image into consistent animation rows, a transparent PNG sheet, a GIF preview, engine-friendly JSON, and an optional offline HTML inspector.

## What changed in v4

- Background removal is edge-connected flood fill—not global color deletion—so white eyes, teeth, and belly details inside the sprite are preserved.
- Animation uses coherent body transforms with bounded motion; the swim mode carries a wave through the body into the tail instead of independently shifting rows vertically.
- GIF previews use one shared palette, a reserved transparent index, and explicit frame disposal to reduce flicker and trails.
- Stable CLI validation, deterministic death dissolve, clearer metadata, and a self-contained inspector.
- Better documented source-art workflow and known limitations.

## Quick start

```bash
python -m pip install -r requirements.txt
python scripts/make_sprite_sheet.py raw.png \
  --out build/shark-swim.png --size 64 --frames 16 --mode swim \
  --colors 24 --outline --gif build/shark-swim.gif \
  --meta build/shark-swim.json --inspector build/inspect.html
```

Multi-state atlas:

```bash
python scripts/make_sprite_sheet.py raw.png \
  --out build/boss.png --size 64 --frames 12 \
  --atlas idle,swim,attack,hit,death --colors 24 --outline \
  --gif build/boss-preview.gif --meta build/boss.json
```

Inspect with `preview.html` or open the generated standalone inspector in a browser. No network access is needed at runtime.

## Output layout

- `PNG`: transparent RGBA atlas, one animation per row.
- `GIF`: animated transparent preview of the first row.
- `JSON`: zero-based row indices, frame size/count, FPS, and loop hints.
- `HTML`: optional single-file inspector.

For an atlas with 16 frames of 64×64 sprites and two animation rows, the PNG dimensions are 1024×128. Frame `(column, row)` begins at `(column × 64, row × 64)`.

## Source image tips

Use one centered subject on a uniform background with generous margin. State the camera angle and facing direction explicitly. Keep the silhouette fully inside the canvas; avoid cast shadows, glow, text, background props, and extra characters. The tool can remove a flat border-connected background, but it cannot reliably isolate a subject from a complex scene or invent new anatomy/poses.

See [`SKILL.md`](SKILL.md) for the complete AI-agent workflow, prompt checklist, modes, options, and limitations. Run tests with:

```bash
python -m unittest discover -s tests -v
```
