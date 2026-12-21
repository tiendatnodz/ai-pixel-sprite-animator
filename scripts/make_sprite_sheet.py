#!/usr/bin/env python3
import argparse
import json
import math
from PIL import Image


def detect_bg_color(img: Image.Image) -> tuple[int, int, int]:
    px = img.load()
    w, h = img.size
    corners = [px[0, 0][:3], px[w - 1, 0][:3], px[0, h - 1][:3], px[w - 1, h - 1][:3]]
    r = sum(c[0] for c in corners) // 4
    g = sum(c[1] for c in corners) // 4
    b = sum(c[2] for c in corners) // 4
    return (r, g, b)


def remove_bg_and_dehalo(img: Image.Image, tolerance: int = 38) -> Image.Image:
    img = img.convert("RGBA")
    bg = detect_bg_color(img)
    px = img.load()
    w, h = img.size
    tol_sq = tolerance * tolerance

    for y in range(h):
        for x in range(w):
            r, g, b, a = px[x, y]
            dr, dg, db = r - bg[0], g - bg[1], b - bg[2]
            if dr * dr + dg * dg + db * db <= tol_sq:
                px[x, y] = (0, 0, 0, 0)

    # 1px de-halo pass: clean semi-transparent or bg-tinted edge pixels
    tol_edge_sq = (tolerance * 1.45) ** 2
    to_clear = []
    for y in range(1, h - 1):
        for x in range(1, w - 1):
            if px[x, y][3] == 0:
                continue
            has_empty_neighbor = any(
                px[x + dx, y + dy][3] == 0
                for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1))
            )
            if has_empty_neighbor:
                r, g, b, _ = px[x, y]
                dr, dg, db = r - bg[0], g - bg[1], b - bg[2]
                if dr * dr + dg * dg + db * db <= tol_edge_sq:
                    to_clear.append((x, y))
    for x, y in to_clear:
        px[x, y] = (0, 0, 0, 0)

    bbox = img.getbbox()
    return img.crop(bbox) if bbox else img


def fit_nearest(img: Image.Image, size: int, colors: int) -> Image.Image:
    pad = max(2, size // 16)
    img.thumbnail((size - pad * 2, size - pad * 2), Image.Resampling.NEAREST)
    if colors > 0:
        alpha = img.getchannel("A")
        rgb = img.convert("RGB").quantize(colors=colors, method=Image.Quantize.MEDIANCUT).convert("RGBA")
        rgb.putalpha(alpha)
        img = rgb
    canvas = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    canvas.paste(img, ((size - img.width) // 2, (size - img.height) // 2), img)
    return canvas


def animate_sheet(sprite: Image.Image, size: int, frames: int, mode: str, submerge: bool) -> list[Image.Image]:
    src = sprite.load()
    out_frames = []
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
                if t_norm < 0.35:
                    dx = round(-t_norm * 10)
                    dy = 0
                elif t_norm < 0.6:
                    dx = round((t_norm - 0.35) * 28)
                    dy = round(-2)
                else:
                    dx = round((1.0 - t_norm) * 10)
                    dy = 0
            elif mode == "idle":
                dx = 0
                dy = round(math.sin(phase) * 1.5)
            else:  # float
                dx = round(math.sin(phase) * 1.5)
                dy = round(math.cos(phase) * 2.5)

            for x in range(size):
                nx, ny = x + dx, y + dy
                if 0 <= nx < size and 0 <= ny < size:
                    r, g, b, a = src[x, y]
                    if a > 0:
                        pulse = int(math.sin(phase + t * 3.0) * 15) if mode == "swim" else 0
                        if mode == "attack" and 0.35 <= t_norm < 0.55:
                            r = min(255, r + 45)
                            g = min(255, g + 45)
                            b = min(255, b + 45)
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
    ap = argparse.ArgumentParser(description="Convert static AI image into animated pixel-art sprite sheet")
    ap.add_argument("input", help="Path to input image")
    ap.add_argument("--out", default="sprite_sheet.png", help="Output sprite sheet PNG")
    ap.add_argument("--size", type=int, default=64, help="Frame width/height in pixels")
    ap.add_argument("--frames", type=int, default=16, help="Number of animation frames")
    ap.add_argument("--mode", choices=["swim", "walk", "attack", "idle", "float"], default="swim", help="Animation mode")
    ap.add_argument("--tolerance", type=int, default=38, help="Background color removal tolerance")
    ap.add_argument("--colors", type=int, default=0, help="Optional palette quantization color count (e.g. 16, 32)")
    ap.add_argument("--submerge", action="store_true", help="Apply underwater tinting")
    ap.add_argument("--meta", default="", help="Optional JSON metadata output path")
    ap.add_argument("--gif", default="", help="Optional animated GIF preview path")
    args = ap.parse_args()

    raw = Image.open(args.input)
    clean = remove_bg_and_dehalo(raw, args.tolerance)
    base = fit_nearest(clean, args.size, args.colors)
    frames = animate_sheet(base, args.size, args.frames, args.mode, args.submerge)

    sheet = Image.new("RGBA", (args.size * args.frames, args.size), (0, 0, 0, 0))
    for i, fr in enumerate(frames):
        sheet.paste(fr, (i * args.size, 0), fr)
    sheet.save(args.out)
    print(f"Saved sprite sheet: {args.out} ({args.size * args.frames}x{args.size}, {args.frames} frames)")

    if args.meta:
        meta = {
            "frameWidth": args.size,
            "frameHeight": args.size,
            "frames": args.frames,
            "mode": args.mode,
            "fps": 15 if args.mode in ("swim", "attack") else 10,
            "sheet": args.out,
        }
        with open(args.meta, "w", encoding="utf-8") as f:
            json.dump(meta, f, indent=2)
        print(f"Saved metadata: {args.meta}")

    if args.gif:
        gif_frames = [fr.convert("P", palette=Image.Palette.ADAPTIVE) for fr in frames]
        gif_frames[0].save(args.gif, save_all=True, append_images=gif_frames[1:], duration=65, loop=0)
        print(f"Saved GIF preview: {args.gif}")


if __name__ == "__main__":
    main()
