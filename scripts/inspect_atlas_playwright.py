#!/usr/bin/env python3
"""Render sprite-atlas frames in Chromium via Playwright for visual QA.

The script creates screenshots and a machine-readable report. Agents should
open the screenshots and visually inspect them; passing automated checks alone
is not a substitute for reviewing the art.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path


def safe_name(value: str) -> str:
    result = re.sub(r"[^a-zA-Z0-9_-]+", "-", value).strip("-")
    return result or "row"


def parse_args() -> argparse.Namespace:
    ap = argparse.ArgumentParser(description="Screenshot every atlas row at several animation phases using Playwright Chromium.")
    ap.add_argument("--sheet", required=True, help="Sprite-sheet PNG")
    ap.add_argument("--size", type=int, default=0, help="Frame size; inferred from --meta or defaults to 64")
    ap.add_argument("--meta", default="", help="Optional metadata JSON from make_sprite_sheet.py")
    ap.add_argument("--preview", default=str(Path(__file__).resolve().parents[1] / "preview.html"), help="Offline inspector HTML")
    ap.add_argument("--out-dir", default="build/playwright-inspection", help="Screenshot/report directory")
    ap.add_argument("--samples", type=int, default=4, help="Distinct phases to inspect in each row")
    ap.add_argument("--headed", action="store_true", help="Show Chromium UI (useful during manual debugging)")
    args = ap.parse_args()
    if args.samples < 1 or args.samples > 16:
        ap.error("--samples must be between 1 and 16")
    return args


def main() -> int:
    args = parse_args()
    sheet = Path(args.sheet).resolve()
    preview = Path(args.preview).resolve()
    out_dir = Path(args.out_dir).resolve()
    if not sheet.is_file():
        raise SystemExit(f"error: atlas not found: {sheet}")
    if not preview.is_file():
        raise SystemExit(f"error: inspector HTML not found: {preview}")

    meta = {}
    if args.meta:
        meta_path = Path(args.meta)
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
    size = args.size or int(meta.get("frameWidth", 64))
    if size < 16:
        raise SystemExit("error: --size must be at least 16")
    from PIL import Image
    with Image.open(sheet) as image:
        width, height = image.size
    if width % size or height % size:
        raise SystemExit(f"error: sheet {width}x{height} is not divisible by frame size {size}")
    columns, rows = width // size, height // size
    names_by_row = {int(value.get("row", index)): name for index, (name, value) in enumerate(meta.get("animations", {}).items()) if isinstance(value, dict)}

    try:
        from playwright.sync_api import sync_playwright
    except ImportError as exc:
        raise SystemExit("Playwright is required. Install requirements-dev.txt, then run: python -m playwright install chromium") from exc

    out_dir.mkdir(parents=True, exist_ok=True)
    report = {
        "sheet": str(sheet), "frameSize": size, "columns": columns, "rows": rows,
        "screenshots": [], "checks": [],
    }
    failures = []
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=not args.headed)
        page = browser.new_page(viewport={"width": 1120, "height": 920}, device_scale_factor=1)
        page.goto(preview.as_uri(), wait_until="load")
        page.locator("#png").set_input_files(str(sheet))
        page.wait_for_function("document.querySelector('#status').textContent.includes('PNG')")
        page.locator("#size").fill(str(size))
        page.locator("#size").dispatch_event("change")
        page.wait_for_timeout(100)
        if page.locator("#play").inner_text() == "Pause":
            page.locator("#play").click()
        if page.locator("#row option").count() != rows:
            failures.append(f"Inspector exposed {page.locator('#row option').count()} rows; expected {rows}")

        for row in range(rows):
            page.locator("#row").select_option(str(row))
            row_label = names_by_row.get(row, f"row-{row:02d}")
            phase_hashes = []
            samples = min(columns, args.samples)
            for sample in range(samples):
                frame = round(sample * columns / samples) % columns
                page.locator("#frame").evaluate(
                    "(el, v) => { el.value = String(v); el.dispatchEvent(new Event('input', {bubbles:true})); }",
                    frame,
                )
                page.wait_for_timeout(40)
                metrics = page.locator("canvas").evaluate("""canvas => {
                  const {data}=canvas.getContext('2d').getImageData(0,0,canvas.width,canvas.height);
                  let minX=canvas.width,minY=canvas.height,maxX=-1,maxY=-1,count=0,hash=2166136261;
                  for(let i=0;i<data.length;i+=4){
                    hash=Math.imul(hash ^ data[i],16777619); hash=Math.imul(hash ^ data[i+1],16777619);
                    hash=Math.imul(hash ^ data[i+2],16777619); hash=Math.imul(hash ^ data[i+3],16777619);
                    if(data[i+3]>8){const p=i/4,x=p%canvas.width,y=Math.floor(p/canvas.width);count++;minX=Math.min(minX,x);minY=Math.min(minY,y);maxX=Math.max(maxX,x);maxY=Math.max(maxY,y)}
                  }
                  return {count,bbox:count?[minX,minY,maxX+1,maxY+1]:null,hash:(hash>>>0).toString(16)};
                }""")
                phase_hashes.append(metrics["hash"])
                if metrics["count"] < 12 or not metrics["bbox"]:
                    failures.append(f"{row_label}, frame {frame}: blank or near-blank render ({metrics['count']} pixels)")
                elif metrics["bbox"][0] <= 1 or metrics["bbox"][1] <= 1 or metrics["bbox"][2] >= 383 or metrics["bbox"][3] >= 383:
                    failures.append(f"{row_label}, frame {frame}: sprite touches inspector canvas edge: {metrics['bbox']}")
                name = f"{safe_name(row_label)}-frame-{frame:03d}.png"
                shot = out_dir / name
                page.locator("canvas").screenshot(path=str(shot))
                report["screenshots"].append(name)
                report["checks"].append({"row": row, "animation": row_label, "frame": frame, **metrics})
            if columns > 1 and len(set(phase_hashes)) < 2:
                failures.append(f"{row_label}: sampled animation frames look identical; check for static motion")
        browser.close()

    report["failures"] = failures
    (out_dir / "report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(f"Playwright inspected {rows} row(s), {columns} frame(s)/row. Screenshots: {out_dir}")
    print(f"Report: {out_dir / 'report.json'}")
    if failures:
        for failure in failures:
            print(f"FAIL: {failure}", file=sys.stderr)
        return 1
    print("Automated visual-QA checks passed. Manually open and review the screenshots before shipping.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
