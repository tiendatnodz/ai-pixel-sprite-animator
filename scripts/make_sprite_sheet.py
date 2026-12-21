#!/usr/bin/env python3
import argparse
import math
from PIL import Image


def remove_white_bg(img: Image.Image, threshold: int = 235) -> Image.Image:
    img = img.convert("RGBA")
    px = img.load()
    w, h = img.size
    for y in range(h):
        for x in range(w):
            r, g, b, a = px[x, y]
            if r > threshold and g > threshold and b > threshold:
                px[x, y] = (0, 0, 0, 0)
    bbox = img.getbbox()
    return img.crop(bbox) if bbox else img


def fit_nearest(img: Image.Image, size: int) -> Image.Image:
    pad = max(2, size // 16)
    img.thumbnail((size - pad * 2, size - pad * 2), Image.Resampling.NEAREST)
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
        for y in range(size):
            t = y / max(1, size - 1)
            if mode == "swim":
                amp_x = 1.8 + (t ** 1.2) * (size * 0.065)
                dx = round(math.sin(phase + t * 4.0) * amp_x)
                dy = round(math.cos(phase + t * 2.5) * 2.0)
            elif mode == "idle":
                dx = 0
                dy = round(math.sin(phase) * 1.5)
            else:
                dx = round(math.sin(phase) * 1.5)
                dy = round(math.cos(phase) * 2.0)

            for x in range(size):
                nx, ny = x + dx, y + dy
                if 0 <= nx < size and 0 <= ny < size:
                    r, g, b, a = src[x, y]
                    if a > 0:
                        pulse = int(math.sin(phase + t * 3.0) * 15)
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
        out_frames.append(frame)
    return out_frames


def main():
    ap = argparse.ArgumentParser(description="Convert static AI image into animated pixel-art sprite sheet")
    ap.add_argument("input", help="Path to input image")
    ap.add_argument("--out", default="sprite_sheet.png", help="Output sprite sheet PNG")
    ap.add_argument("--size", type=int, default=64, help="Frame width/height in pixels")
    ap.add_argument("--frames", type=int, default=16, help="Number of animation frames")
    ap.add_argument("--mode", choices=["swim", "idle", "float"], default="swim", help="Animation mode")
    ap.add_argument("--submerge", action="store_true", help="Apply underwater tinting")
    ap.add_argument("--gif", default="", help="Optional animated GIF preview path")
    args = ap.parse_args()

    raw = Image.open(args.input)
    clean = remove_white_bg(raw)
    base = fit_nearest(clean, args.size)
    frames = animate_sheet(base, args.size, args.frames, args.mode, args.submerge)

    sheet = Image.new("RGBA", (args.size * args.frames, args.size), (0, 0, 0, 0))
    for i, fr in enumerate(frames):
        sheet.paste(fr, (i * args.size, 0), fr)
    sheet.save(args.out)
    print(f"Saved sprite sheet: {args.out} ({args.size * args.frames}x{args.size}, {args.frames} frames)")

    if args.gif:
        gif_frames = [fr.convert("P", palette=Image.Palette.ADAPTIVE) for fr in frames]
        gif_frames[0].save(args.gif, save_all=True, append_images=gif_frames[1:], duration=65, loop=0)
        print(f"Saved GIF preview: {args.gif}")


if __name__ == "__main__":
    main()
