---
name: ai-pixel-sprite-animator
description: Ultimate v3.0 AI Skill to convert static AI-generated images into multi-state 2D pixel-art sprite atlases with auto de-halo, 1px pixel outlines, palette quantization, hit/death VFX, engine JSON metadata, and an interactive HTML5 inspector.
---

# AI Pixel Sprite Animator Skill (v3.0 Ultimate)

Transform any static AI-generated image into a complete, multi-animation 2D pixel-art sprite atlas ready for SDL3, Godot, Unity, Phaser, or HTML5 Canvas.

## 1. MANDATORY Step 1: Generate 1 Asset with AI First
- **REQUIRED:** Before running any Python script, the AI agent **MUST** call its image generation tool (e.g. `generate_image`) to create 1 static 2D pixel-art asset first (unless the user explicitly supplied an existing image file).
- Request a **single centered subject** on a **solid uniform background** (pure white or `#FF00FF`), `no text, no UI, no shadow, crisp pixel edges`.
- Request a **single centered subject** on a **solid uniform background** (pure white or `#FF00FF`), `no text, no UI, no shadow, crisp pixel edges`.

## 2. Animation Modes
- `swim`: Full-body sinusoidal S-wave + tilt + bioluminescent scale pulse.
- `walk`: Rhythmic stride bob + subtle sway.
- `attack`: Wind-up pull-back + fast forward lunge + impact flash.
- `idle`: Gentle breathing bob.
- `float`: Smooth hover.
- `hit`: Damage flash + knockback shake.
- `death`: Pixel-dissolve & fade out.

## 3. Single-Row or Multi-Row Master Atlas (`--atlas`)
Generate a **single animation**:
```bash
python scripts/make_sprite_sheet.py input.png --out swim.png --size 64 --frames 16 --mode swim --outline --colors 32 --gif preview.gif
```

Generate a **complete Multi-State Boss/Character Atlas** (rows: `idle,swim,attack,hit,death`):
```bash
python scripts/make_sprite_sheet.py input.png --out atlas.png --size 64 --frames 12 --atlas idle,swim,attack,hit,death --outline --colors 32 --meta atlas.json --gif preview.gif
```

## 4. Visual Inspection
Open `preview.html` in any browser and drag-and-drop `atlas.png` + `atlas.json` to inspect every row at `1x–8x` pixel-perfect zoom over Ocean, Land, or Dark backgrounds.
