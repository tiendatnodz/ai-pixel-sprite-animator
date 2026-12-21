# Changelog

## 5.0.0

- Added a mandatory upfront user decision for 8-bit, 16-bit, 32-bit, or custom visual style before asset generation.
- Added a required Playwright/Chromium atlas-inspection script with multi-phase screenshots, blank/clipping/static-frame checks, and a JSON report.
- Added Playwright development dependencies and a browser-backed CI QA step.
- Updated agent workflow and docs to require opening and visually reviewing all sampled screenshots.

## 4.0.0

- Replaced global background-color deletion with edge-connected flood-fill removal.
- Reworked swim animation to use a coherent horizontal body wave, bounded rotation, and subtle whole-body glide; removed row-wise vertical tearing.
- Improved palette quantization and one-pixel outline handling.
- Added stable, transparent GIF palette/disposal handling.
- Expanded metadata with schema version, frame rate, row count, loop hints, and origin.
- Added CLI validation, `--fps`, `--inspector`, and `--version`.
- Rebuilt the offline atlas inspector and added unit tests.
