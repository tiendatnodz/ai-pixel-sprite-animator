---
name: ai-pixel-sprite-animator
description: Production-grade skill to convert static AI-generated images into crisp, de-haloed, palette-quantized, multi-frame animated 2D pixel-art sprite sheets with engine metadata.
---

# AI Pixel Sprite Animator Skill (v2.0)

Use this skill to transform any static AI-generated image into an authentic, engine-ready 2D pixel-art sprite sheet.

## 1. Prompting Strategy (Before Generation)
- Always request a **single centered subject** on a **solid, uniform background** (pure white or pure magenta `#FF00FF`).
- Explicitly forbid text, UI, drop shadows, and ground planes: `no text, no UI, no shadow, crisp pixel edges`.
- Match the camera angle of the target game (`top-down 3/4` for RPGs, `side-view` for platformers).

## 2. Animation Mode Decision Matrix
Choose `--mode` based on the creature/object type:
- `swim`: Sea monsters, fish, serpents, eels (full-body sinusoidal S-wave + dynamic tilt + bioluminescent pulse).
- `walk`: Characters, crabs, land mobs (rhythmic stride bob + subtle horizontal sway).
- `attack`: Bosses, melee units (wind-up pull-back + fast forward lunge + impact flash).
- `idle`: NPCs, standing units (gentle breathing squash/bob).
- `float`: Ghosts, jellyfish, drones, orbs (smooth vertical/horizontal hover).

## 3. Running the Upgraded CLI
```bash
python scripts/make_sprite_sheet.py input.png \
  --out sheet.png \
  --size 64 \
  --frames 16 \
  --mode swim \
  --colors 32 \
  --meta sheet.json \
  --gif preview.gif
```

### Key Flags
- `--tolerance 38`: Euclidean color distance for corner-sampled background removal (handles off-white, dark, or chroma backgrounds).
- `--colors 32`: Quantizes smooth AI gradients into an authentic 32-color retro pixel-art palette.
- `--submerge`: Applies deep-water teal tinting + 85% alpha for underwater entities.
- `--meta sheet.json`: Exports frame dimensions, count, and recommended FPS for engines.

## 4. Mandatory Quality Gate (Self-Verification)
Before delivering to the user, **always** verify:
1. Output image dimensions equal `(size * frames) x size`.
2. Background is 100% transparent with no white/dark edge halo.
3. Inspect `--gif preview.gif` to confirm smooth looping and lively motion.
