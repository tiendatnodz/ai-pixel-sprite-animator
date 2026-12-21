---
name: ai-pixel-sprite-animator
description: Convert static AI-generated images into crisp, transparent, multi-frame animated 2D pixel-art sprite sheets for SDL3, HTML5 Canvas, Godot, or Unity.
---

# AI Pixel Sprite Animator Skill

Use this skill whenever you need to turn a static AI-generated creature, character, or prop image into a production-ready animated 2D pixel-art sprite sheet.

## Workflow for AI Agents

1. **Generate a Clean Source Asset**
   - Prompt the image generator for a **single centered subject** on a **solid pure white (or solid chroma) background**, with **no text, no UI, and crisp pixel edges**.
   - Example prompt: `2D pixel art sea monster boss sprite, top-down 3/4 view, centered single creature on a solid pure white background, no text, crisp pixel edges`

2. **Process & Animate with `scripts/make_sprite_sheet.py`**
   - Run:
     ```bash
     python scripts/make_sprite_sheet.py input.png --out sheet.png --size 64 --frames 16 --mode swim
     ```
   - Options:
     - `--size`: Target frame size in pixels (e.g. `32`, `48`, `64`).
     - `--frames`: Number of animation frames (default `16`).
     - `--mode`: `swim` (full-body S-wave + tilt), `idle` (breathing bob), or `float` (gentle hover).
     - `--submerge`: Apply deep-water tinting + transparency for underwater creatures.
     - `--gif preview.gif`: Also export an animated GIF preview.

3. **Integrate into Game Engine**
   - **SDL3 (C++):**
     ```cpp
     SDL_FRect src{ float(frame * 64), 0.0f, 64.0f, 64.0f };
     SDL_RenderTexture(renderer, spriteSheetTex, &src, &dst);
     ```
   - **HTML5 Canvas (JS):**
     ```js
     ctx.drawImage(sheet, frame * 64, 0, 64, 64, x, y, 64, 64);
     ```
