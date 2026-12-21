#!/usr/bin/env python3
"""Turn one pixel-art source image into a clean transparent sprite atlas."""
from __future__ import annotations

import argparse
import json
import math
import random
import statistics
from collections import deque
from pathlib import Path
from typing import Iterable

from PIL import Image, ImageChops, ImageEnhance, ImageOps

VERSION = "4.0.0"
MODES = ("idle", "swim", "walk", "float", "attack", "hit", "death")
ALIASES = {"hover": "float"}


def _distance_sq(rgb: tuple[int, int, int], bg: tuple[int, int, int]) -> int:
    return sum((int(rgb[i]) - int(bg[i])) ** 2 for i in range(3))


def remove_bg_and_dehalo(image: Image.Image, tolerance: int = 36) -> Image.Image:
    """Remove only background pixels connected to the canvas edge.

    Unlike global color replacement, flood-fill preserves matching colors inside
    the subject (for example white teeth, belly markings, or eye highlights).
    Existing transparent pixels are respected.
    """
    if not 0 <= tolerance <= 255:
        raise ValueError("tolerance must be between 0 and 255")
    rgba = image.convert("RGBA")
    w, h = rgba.size
    if not w or not h:
        return rgba
    px = rgba.load()
    corners = [px[0, 0], px[w - 1, 0], px[0, h - 1], px[w - 1, h - 1]]
    # A fully transparent corner usually indicates an already-cut-out PNG.
    if all(c[3] == 0 for c in corners):
        bbox = rgba.getchannel("A").getbbox()
        return rgba.crop(bbox) if bbox else rgba
    bg = tuple(int(statistics.median(c[i] for c in corners)) for i in range(3))
    limit = tolerance * tolerance
    seen = bytearray(w * h)
    queue: deque[tuple[int, int]] = deque()

    def enqueue(x: int, y: int) -> None:
        idx = y * w + x
        if seen[idx]:
            return
        seen[idx] = 1
        if px[x, y][3] and _distance_sq(px[x, y][:3], bg) <= limit:
            queue.append((x, y))

    for x in range(w):
        enqueue(x, 0)
        if h > 1:
            enqueue(x, h - 1)
    for y in range(1, h - 1):
        enqueue(0, y)
        if w > 1:
            enqueue(w - 1, y)

    cleared = bytearray(w * h)
    while queue:
        x, y = queue.popleft()
        idx = y * w + x
        cleared[idx] = 1
        if x:
            enqueue(x - 1, y)
        if x + 1 < w:
            enqueue(x + 1, y)
        if y:
            enqueue(x, y - 1)
        if y + 1 < h:
            enqueue(x, y + 1)

    # Clear only near-edge fringe pixels close to the background color. This
    # reduces pale halos without eating interior colors or isolated highlights.
    fringe_limit = int((tolerance * 1.25) ** 2)
    for y in range(h):
        for x in range(w):
            idx = y * w + x
            if cleared[idx]:
                px[x, y] = (0, 0, 0, 0)
                continue
            if px[x, y][3] == 0:
                continue
            touches_bg = any(
                0 <= nx < w and 0 <= ny < h and cleared[ny * w + nx]
                for nx, ny in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1))
            )
            if touches_bg and _distance_sq(px[x, y][:3], bg) <= fringe_limit:
                px[x, y] = (0, 0, 0, 0)

    bbox = rgba.getchannel("A").getbbox()
    return rgba.crop(bbox) if bbox else rgba


def quantize_rgba(image: Image.Image, colors: int) -> Image.Image:
    if colors <= 0:
        return image.convert("RGBA")
    rgba = image.convert("RGBA")
    alpha = rgba.getchannel("A")
    rgb = rgba.convert("RGB").quantize(colors=colors, method=Image.Quantize.MEDIANCUT)
    out = rgb.convert("RGBA")
    out.putalpha(alpha)
    return out


def add_pixel_outline(image: Image.Image, color=(10, 22, 38, 255)) -> Image.Image:
    """Add a one-pixel, four-connected outline without cropping the sprite."""
    src = image.convert("RGBA")
    alpha = src.getchannel("A")
    expanded = ImageChops.offset(alpha, 0, -1)
    for dy in (1, -1):
        expanded = ImageChops.lighter(expanded, ImageChops.offset(alpha, 0, dy))
    for dx in (1, -1):
        expanded = ImageChops.lighter(expanded, ImageChops.offset(alpha, dx, 0))
    # ImageChops.offset wraps at edges; clear wraparound borders explicitly.
    pix = expanded.load()
    w, h = expanded.size
    for x in range(w):
        pix[x, 0] = 0
        pix[x, h - 1] = 0
    for y in range(h):
        pix[0, y] = 0
        pix[w - 1, y] = 0
    outline = Image.new("RGBA", src.size, color)
    outline.putalpha(expanded)
    out = Image.alpha_composite(outline, src)
    return out


def fit_sprite(image: Image.Image, size: int, colors: int = 0, outline: bool = False) -> Image.Image:
    if size < 16:
        raise ValueError("frame size must be at least 16 pixels")
    rgba = image.convert("RGBA")
    bbox = rgba.getchannel("A").getbbox()
    if bbox:
        rgba = rgba.crop(bbox)
    pad = max(3, size // 10)
    rgba.thumbnail((size - 2 * pad, size - 2 * pad), Image.Resampling.NEAREST)
    rgba = quantize_rgba(rgba, colors)
    canvas = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    canvas.alpha_composite(rgba, ((size - rgba.width) // 2, (size - rgba.height) // 2))
    if outline:
        canvas = add_pixel_outline(canvas)
    return canvas


def _translate(image: Image.Image, dx: int = 0, dy: int = 0) -> Image.Image:
    out = Image.new("RGBA", image.size, (0, 0, 0, 0))
    out.paste(image, (int(dx), int(dy)), image)
    return out


def _body_wave(sprite: Image.Image, phase: float, strength: float = 1.0) -> Image.Image:
    """Bend a vertical, top-down swimmer smoothly, with no per-row Y tearing."""
    size = sprite.width
    out = Image.new("RGBA", sprite.size, (0, 0, 0, 0))
    amp = max(1.0, size * 0.082) * strength
    src = sprite
    for y in range(size):
        t = y / max(1, size - 1)
        envelope = t ** 1.35
        dx = round(amp * envelope * math.sin(phase - t * math.pi * 1.5) + 0.04 * size * math.sin(phase))
        band = src.crop((0, y, size, y + 1))
        out.paste(band, (dx, y), band)
    return out


def animate_frame(sprite: Image.Image, mode: str, frame: int, frames: int) -> Image.Image:
    mode = ALIASES.get(mode, mode)
    phase = 2 * math.pi * frame / max(1, frames)
    t = frame / max(1, frames - 1)
    size = sprite.width
    out = sprite.copy()

    if mode == "swim":
        out = _body_wave(out, phase)
        out = out.rotate(math.sin(phase) * 2.4, resample=Image.Resampling.NEAREST, center=(size / 2, size / 2))
        out = _translate(out, round(math.sin(phase + math.pi / 2) * 1.0), round(math.sin(phase + 0.6) * 0.8))
    elif mode in ("idle", "float"):
        dy = round(math.sin(phase) * (1 if mode == "idle" else 2))
        out = _translate(out, 0, dy)
    elif mode == "walk":
        out = _translate(out, round(math.sin(phase) * 1.5), round(-abs(math.sin(phase)) * 2))
        out = out.rotate(math.sin(phase) * 2, resample=Image.Resampling.NEAREST, center=(size / 2, size / 2))
    elif mode == "attack":
        # Wind up, then a short forward lunge, then settle back.
        if t < 0.28:
            dy = round(t / 0.28 * 2)
        elif t < 0.56:
            dy = round(2 - (t - 0.28) / 0.28 * max(4, size * 0.10))
        else:
            dy = round(-max(4, size * 0.10) * (1 - (t - 0.56) / 0.44))
        out = _translate(out, 0, dy)
        if 0.28 <= t <= 0.56:
            out = ImageEnhance.Brightness(out).enhance(1.22)
    elif mode == "hit":
        shake = round(math.sin(frame * 2.6) * max(2, size * 0.045))
        out = _translate(out, shake, 0)
        if frame % 2 == 0:
            rgb = out.convert("RGB")
            red = Image.new("RGB", out.size, (255, 70, 70))
            flash = Image.blend(rgb, red, 0.42).convert("RGBA")
            flash.putalpha(out.getchannel("A"))
            out = flash
    elif mode == "death":
        # Deterministic dissolve; the same atlas rebuilds identically every run.
        out = out.rotate(math.sin(phase) * 3, resample=Image.Resampling.NEAREST, center=(size / 2, size / 2))
        alpha = out.getchannel("A")
        fade = max(0.0, 1.0 - t)
        alpha = alpha.point(lambda a: int(a * fade))
        out.putalpha(alpha)
        rng = random.Random(1729 + frame)
        pix = out.load()
        for y in range(size):
            for x in range(size):
                if pix[x, y][3] and rng.random() < t * 0.7:
                    pix[x, y] = (0, 0, 0, 0)
    return out


def _save_gif(frames: list[Image.Image], path: Path, fps: int) -> None:
    if not frames:
        return
    # One shared palette prevents color flicker between frames. Index 255 is
    # reserved for transparent pixels and the GIF is explicitly disposed per frame.
    w, h = frames[0].size
    contact = Image.new("RGB", (w * len(frames), h), (0, 0, 0))
    for i, frame in enumerate(frames):
        contact.paste(frame.convert("RGB"), (i * w, 0), frame.getchannel("A"))
    palette_source = contact.quantize(colors=255, method=Image.Quantize.MEDIANCUT)
    palette = palette_source.getpalette() or [0] * 768
    palette = palette[:768] + [0] * max(0, 768 - len(palette))
    palette[255 * 3:255 * 3 + 3] = [0, 0, 0]
    pal_frames = []
    for frame in frames:
        pal = frame.convert("RGB").quantize(palette=palette_source)
        indices = pal.tobytes()
        alpha = frame.getchannel("A").tobytes()
        pal.putdata([idx if a else 255 for idx, a in zip(indices, alpha)])
        pal.putpalette(palette)
        pal.info["transparency"] = 255
        pal_frames.append(pal)
    pal_frames[0].save(
        path, save_all=True, append_images=pal_frames[1:],
        duration=max(20, round(1000 / max(1, fps))), loop=0,
        transparency=255, disposal=2, optimize=False,
    )


def _write_inspector(path: Path, sheet_name: str, frame_size: int, frame_count: int, modes: list[str]) -> None:
    payload = json.dumps({"sheet": sheet_name, "frameWidth": frame_size, "frameHeight": frame_size,
                          "framesPerRow": frame_count, "animations": {m: i for i, m in enumerate(modes)}})
    html = f'''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Sprite Inspector</title>
<style>body{{margin:0;background:#09131e;color:#e5edf5;font:15px system-ui;padding:24px}}main{{max-width:900px;margin:auto}}h1{{color:#91e5c2}}canvas{{image-rendering:pixelated;background-color:#0b2632;border:1px solid #345;padding:18px;max-width:min(80vw,640px);max-height:70vh}}label,button,select,input{{margin:6px;padding:7px;background:#142333;color:#eff;border:1px solid #345;border-radius:6px}}.row{{display:flex;gap:8px;flex-wrap:wrap;align-items:center}}small{{color:#9badbf}}</style>
<main><h1>Pixel Sprite Inspector</h1><p>Drop an atlas PNG here or choose a file. Nearest-neighbor preview; no network required.</p><div class="row"><label>Atlas <input id="file" type="file" accept="image/png"></label><label>Frame <input id="size" type="number" value="{frame_size}" min="16"></label><label>FPS <input id="fps" type="number" value="12" min="1" max="60"></label><label>Row <select id="row"></select></label><label>Background <select id="bg"><option value="#0b2632">Ocean</option><option value="#344832">Land</option><option value="#111">Dark</option><option value="#f6f6f6">Light</option></select></label><button id="toggle">Pause</button></div><canvas id="cv" width="256" height="256"></canvas><small id="status"></small></main>
<script>const defaults={payload};let img=null,frame=0,last=0,playing=true;const cv=document.querySelector('#cv'),ctx=cv.getContext('2d');ctx.imageSmoothingEnabled=false;const row=document.querySelector('#row');defaults.animations&&Object.keys(defaults.animations).forEach((m,i)=>{{let o=document.createElement('option');o.value=i;o.textContent=m;row.append(o)}});document.querySelector('#size').value=defaults.frameWidth;document.querySelector('#file').onchange=e=>load(e.target.files[0]);function load(f){{if(!f)return;let u=URL.createObjectURL(f),im=new Image();im.onload=()=>{{img=im;frame=0;document.querySelector('#status').textContent=im.width+'×'+im.height+' · '+Math.floor(im.width/(+document.querySelector('#size').value))+' frames/row';URL.revokeObjectURL(u)}};im.src=u}}document.addEventListener('dragover',e=>e.preventDefault());document.addEventListener('drop',e=>{{e.preventDefault();load(e.dataTransfer.files[0])}});document.querySelector('#bg').onchange=e=>cv.style.background=e.target.value;document.querySelector('#toggle').onclick=e=>{{playing=!playing;e.target.textContent=playing?'Pause':'Play'}};function draw(t){{requestAnimationFrame(draw);if(!img)return;const s=Math.max(1,+document.querySelector('#size').value||64),cols=Math.max(1,Math.floor(img.width/s)),r=+row.value||0;if(playing&&t-last>1000/(+document.querySelector('#fps').value||12)){{frame=(frame+1)%cols;last=t}}ctx.clearRect(0,0,cv.width,cv.height);ctx.drawImage(img,frame*s,r*s,s,s,0,0,cv.width,cv.height)}}requestAnimationFrame(draw)</script></html>'''
    path.write_text(html, encoding="utf-8")


def build_atlas(input_path: Path, out_path: Path, size: int, frames: int, modes: list[str],
                tolerance: int, colors: int, outline: bool, submerge: bool,
                meta_path: Path | None, gif_path: Path | None, fps: int,
                inspector_path: Path | None) -> None:
    if not input_path.is_file():
        raise FileNotFoundError(f"input image not found: {input_path}")
    if frames < 1 or frames > 256:
        raise ValueError("frames must be in the range 1–256")
    if size < 16 or size > 1024:
        raise ValueError("size must be in the range 16–1024")
    if colors < 0 or colors > 256:
        raise ValueError("colors must be in the range 0–256")
    cleaned = remove_bg_and_dehalo(Image.open(input_path), tolerance)
    base = fit_sprite(cleaned, size, colors, outline)
    if submerge:
        r, g, b, a = base.split()
        base = Image.merge("RGBA", (r.point(lambda v: int(v * .65)),
                                      g.point(lambda v: int(v * .90)),
                                      b.point(lambda v: min(255, int(v * 1.05 + 15))), a))
    sheet = Image.new("RGBA", (size * frames, size * len(modes)), (0, 0, 0, 0))
    first_row: list[Image.Image] = []
    for row_idx, mode in enumerate(modes):
        row_frames = [animate_frame(base, mode, f, frames) for f in range(frames)]
        if row_idx == 0:
            first_row = row_frames
        for col_idx, frame in enumerate(row_frames):
            sheet.alpha_composite(frame, (col_idx * size, row_idx * size))
    out_path.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out_path)
    if meta_path:
        meta_path.parent.mkdir(parents=True, exist_ok=True)
        meta = {
            "schemaVersion": 1,
            "frameWidth": size,
            "frameHeight": size,
            "framesPerRow": frames,
            "frameRate": fps,
            "rows": len(modes),
            "animations": {m: {"row": i, "frames": frames, "loop": m not in ("attack", "hit", "death")} for i, m in enumerate(modes)},
            "sheet": out_path.name,
            "origin": "top-left",
            "pixelArt": True,
        }
        meta_path.write_text(json.dumps(meta, indent=2), encoding="utf-8")
    if gif_path:
        gif_path.parent.mkdir(parents=True, exist_ok=True)
        _save_gif(first_row, gif_path, fps)
    if inspector_path:
        inspector_path.parent.mkdir(parents=True, exist_ok=True)
        _write_inspector(inspector_path, out_path.name, size, frames, modes)
    print(f"Saved {out_path} ({sheet.width}×{sheet.height}; {len(modes)} row(s), {frames} frame(s)/row)")


def parse_args(argv: Iterable[str] | None = None) -> argparse.Namespace:
    ap = argparse.ArgumentParser(description="Build transparent, pixel-perfect 2D sprite sheets from a single source image.")
    ap.add_argument("input", help="Source PNG/WebP/JPEG; transparent input is supported")
    ap.add_argument("--out", default="sprite_sheet.png", help="Output RGBA PNG atlas")
    ap.add_argument("--size", type=int, default=64, help="Square frame size in pixels (16–1024)")
    ap.add_argument("--frames", type=int, default=16, help="Frames per animation row (1–256)")
    ap.add_argument("--mode", choices=MODES, default="swim", help="Single animation mode")
    ap.add_argument("--atlas", default="", help="Comma-separated animation rows, e.g. idle,swim,attack,hit,death")
    ap.add_argument("--tolerance", type=int, default=36, help="Edge background color tolerance (0–255)")
    ap.add_argument("--colors", type=int, default=32, help="Palette colors per frame; 0 keeps original RGB colors")
    ap.add_argument("--outline", action="store_true", help="Add a one-pixel dark outline")
    ap.add_argument("--submerge", action="store_true", help="Apply a cool underwater tint")
    ap.add_argument("--meta", default="", help="Write engine-friendly JSON metadata")
    ap.add_argument("--gif", default="", help="Write transparent GIF preview for the first row")
    ap.add_argument("--fps", type=int, default=12, help="GIF/metadata frame rate")
    ap.add_argument("--inspector", default="", help="Write a self-contained HTML atlas inspector")
    ap.add_argument("--version", action="version", version=f"%(prog)s {VERSION}")
    args = ap.parse_args(argv)
    if args.fps < 1 or args.fps > 60:
        ap.error("--fps must be between 1 and 60")
    modes = [ALIASES.get(part.strip(), part.strip()) for part in args.atlas.split(",") if part.strip()] if args.atlas else [args.mode]
    unknown = [m for m in modes if m not in MODES]
    if unknown:
        ap.error(f"unknown animation mode(s): {', '.join(unknown)}")
    if not modes:
        ap.error("--atlas must contain at least one mode")
    args.modes = modes
    return args


def main(argv: Iterable[str] | None = None) -> None:
    args = parse_args(argv)
    try:
        build_atlas(Path(args.input), Path(args.out), args.size, args.frames, args.modes,
                    args.tolerance, args.colors, args.outline, args.submerge,
                    Path(args.meta) if args.meta else None,
                    Path(args.gif) if args.gif else None, args.fps,
                    Path(args.inspector) if args.inspector else None)
    except (OSError, ValueError) as exc:
        raise SystemExit(f"error: {exc}") from exc


if __name__ == "__main__":
    main()
