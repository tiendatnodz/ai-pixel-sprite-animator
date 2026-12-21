#!/usr/bin/env python3
import argparse
import json
import math
import random
from PIL import Image


def detect_bg_color(img: Image.Image) -> tuple[int, int, int]:
    px = img.load()
    w, h = img.size
    corners = [px[0, 0][:3], px[w - 1, 0][:3], px[0, h - 1][:3], px[w - 1, h - 1][:3]]
    return (sum(c[0] for c in corners) // 4, sum(c[1] for c in corners) // 4, sum(c[2] for c in corners) // 4)


def remove_bg_and_dehalo(img: Image.Image, tolerance: int = 38) -> Image.Image:
    img = img.convert("RGBA")
    bg = detect_bg_color(img)
    px = img.load()
    w, h = img.size
    tol_sq = tolerance * tolerance

    for y in range(h):
        for x in range(w):
            r, g, b, _ = px[x, y]
            if (r - bg[0]) ** 2 + (g - bg[1]) ** 2 + (b - bg[2]) ** 2 <= tol_sq:
                px[x, y] = (0, 0, 0, 0)

    tol_edge_sq = (tolerance * 1.45) ** 2
    to_clear = []
    for y in range(1, h - 1):
        for x in range(1, w - 1):
            if px[x, y][3] == 0:
                continue
            if any(px[x + dx, y + dy][3] == 0 for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1))):
                r, g, b, _ = px[x, y]
                if (r - bg[0]) ** 2 + (g - bg[1]) ** 2 + (b - bg[2]) ** 2 <= tol_edge_sq:
                    to_clear.append((x, y))
    for x, y in to_clear:
        px[x, y] = (0, 0, 0, 0)

    bbox = img.getbbox()
    return img.crop(bbox) if bbox else img


def add_pixel_outline(img: Image.Image, col=(10, 22, 30, 255)) -> Image.Image:
    w, h = img.size
    out = img.copy()
    src = img.load()
    dst = out.load()
    for y in range(1, h - 1):
        for x in range(1, w - 1):
            if src[x, y][3] == 0:
                if any(src[x + dx, y + dy][3] > 0 for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1))):
                    dst[x, y] = col
    return out


def fit_nearest(img: Image.Image, size: int, colors: int, outline: bool) -> Image.Image:
    pad = max(3, size // 14)
    img.thumbnail((size - pad * 2, size - pad * 2), Image.Resampling.NEAREST)
    if colors > 0:
        alpha = img.getchannel("A")
        rgb = img.convert("RGB").quantize(colors=colors, method=Image.Quantize.MEDIANCUT).convert("RGBA")
        rgb.putalpha(alpha)
        img = rgb
    canvas = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    canvas.paste(img, ((size - img.width) // 2, (size - img.height) // 2), img)
    if outline:
        canvas = add_pixel_outline(canvas)
    return canvas


def animate_row(sprite: Image.Image, size: int, frames: int, mode: str, submerge: bool) -> list[Image.Image]:
    src = sprite.load()
    out_frames = []
    rng = random.Random(42)
    for f in range(frames):
        frame = Image.new("RGBA", (size, size), (0, 0, 0, 0))
        dst = frame.load()
        phase = f * (2 * math.pi / frames)
        t_norm = f / max(1, frames - 1)

        for y in range(size):
            t = y / max(1, size - 1)
            if mode == "swim":
                amp_x = 1.8 + (t ** 1.2) * (size * 0.065)
                dx = round(math.sin(phase + t * 4.0) * amp_x)
                dy = round(math.cos(phase + t * 2.5) * 2.0)
            elif mode == "walk":
                dx = round(math.sin(phase) * 1.5)
                dy = round(-abs(math.sin(phase)) * 3.0)
            elif mode == "attack":
                dx = round(-t_norm * 10) if t_norm < 0.35 else round((t_norm - 0.35) * 28) if t_norm < 0.6 else round((1.0 - t_norm) * 10)
                dy = -2 if 0.35 <= t_norm < 0.6 else 0
            elif mode == "hit":
                dx = round(math.sin(f * 2.5) * 4.0)
                dy = 0
            elif mode == "death":
                dx = 0
                dy = round(t_norm * 6)
            elif mode == "idle":
                dx, dy = 0, round(math.sin(phase) * 1.5)
            else:
                dx, dy = round(math.sin(phase) * 1.5), round(math.cos(phase) * 2.5)

            for x in range(size):
                nx, ny = x + dx, y + dy
                if 0 <= nx < size and 0 <= ny < size:
                    r, g, b, a = src[x, y]
                    if a > 0:
                        if mode == "death" and rng.random() < t_norm * 0.85:
                            continue
                        pulse = int(math.sin(phase + t * 3.0) * 15) if mode == "swim" else 0
                        if mode == "attack" and 0.35 <= t_norm < 0.55:
                            r, g, b = min(255, r + 45), min(255, g + 45), min(255, b + 45)
                        if mode == "hit" and f % 2 == 0:
                            r, g, b = min(255, r + 90), max(0, g - 20), max(0, b - 20)
                        g2 = max(0, min(255, g + pulse))
                        b2 = max(0, min(255, b + pulse))
                        if submerge:
                            r = int(r * 0.65)
                            g2 = int(g2 * 0.90)
                            b2 = min(255, int(b2 * 1.05 + 15))
                            a = int(a * 0.85)
                        dst[nx, ny] = (r, g2, b2, a)

        if mode == "swim":
            frame = frame.rotate(math.sin(phase) * 4.5, resample=Image.Resampling.NEAREST, center=(size // 2, size // 2))
        elif mode == "walk":
            frame = frame.rotate(math.sin(phase) * 3.0, resample=Image.Resampling.NEAREST, center=(size // 2, size // 2))
        out_frames.append(frame)
    return out_frames


def main():
    ap = argparse.ArgumentParser(description="Ultimate AI Pixel-Art Sprite Atlas Generator (v3.0)")
    ap.add_argument("input", help="Path to input image")
    ap.add_argument("--out", default="sprite_sheet.png", help="Output PNG")
    ap.add_argument("--size", type=int, default=64, help="Frame size in pixels")
    ap.add_argument("--frames", type=int, default=16, help="Frames per animation row")
    ap.add_argument("--mode", choices=["swim", "walk", "attack", "idle", "float", "hit", "death"], default="swim")
    ap.add_argument("--atlas", default="", help="Comma-separated modes for multi-row atlas (e.g. idle,swim,attack,hit,death)")
    ap.add_argument("--tolerance", type=int, default=38)
    ap.add_argument("--colors", type=int, default=0)
    ap.add_argument("--outline", action="store_true", help="Add 1px dark pixel-art outline")
    ap.add_argument("--submerge", action="store_true", help="Apply underwater tinting")
    ap.add_argument("--meta", default="", help="Optional JSON metadata path")
    ap.add_argument("--gif", default="", help="Optional GIF preview path (uses first row)")
    args = ap.parse_args()

    raw = Image.open(args.input)
    clean = remove_bg_and_dehalo(raw, args.tolerance)
    base = fit_nearest(clean, args.size, args.colors, args.outline)

    modes = [m.strip() for m in args.atlas.split(",") if m.strip()] if args.atlas else [args.mode]
    sheet = Image.new("RGBA", (args.size * args.frames, args.size * len(modes)), (0, 0, 0, 0))
    first_row = []

    for row_idx, m in enumerate(modes):
        row_frames = animate_row(base, args.size, args.frames, m, args.submerge)
        if row_idx == 0:
            first_row = row_frames
        for col_idx, fr in enumerate(row_frames):
            sheet.paste(fr, (col_idx * args.size, row_idx * args.size), fr)

    sheet.save(args.out)
    print(f"Saved: {args.out} ({sheet.width}x{sheet.height}, rows={modes}, frames={args.frames})")

    if args.meta:
        meta = {
            "frameWidth": args.size,
            "frameHeight": args.size,
            "framesPerRow": args.frames,
            "animations": {m: i for i, m in enumerate(modes)},
            "sheet": args.out,
        }
        with open(args.meta, "w", encoding="utf-8") as f:
            json.dump(meta, f, indent=2)

    if args.gif and first_row:
        gif_frames = [fr.convert("P", palette=Image.Palette.ADAPTIVE) for fr in first_row]
        gif_frames[0].save(args.gif, save_all=True, append_images=gif_frames[1:], duration=65, loop=0)


if __name__ == "__main__":
    main()
