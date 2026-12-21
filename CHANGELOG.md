# Changelog

## 4.0.0

- Replaced global background-color deletion with edge-connected flood-fill removal.
- Reworked swim animation to use a coherent horizontal body wave, bounded rotation, and subtle whole-body glide; removed row-wise vertical tearing.
- Improved palette quantization and one-pixel outline handling.
- Added stable, transparent GIF palette/disposal handling.
- Expanded metadata with schema version, frame rate, row count, loop hints, and origin.
- Added CLI validation, `--fps`, `--inspector`, and `--version`.
- Rebuilt the offline atlas inspector and added unit tests.
