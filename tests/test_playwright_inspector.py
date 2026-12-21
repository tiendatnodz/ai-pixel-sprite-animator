import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from PIL import Image, ImageDraw

from scripts.make_sprite_sheet import build_atlas

ROOT = Path(__file__).resolve().parents[1]


class PlaywrightVisualQATests(unittest.TestCase):
    def test_inspector_loads_atlas_and_captures_each_phase(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            source = Image.new("RGBA", (48, 48), (248, 248, 248, 255))
            draw = ImageDraw.Draw(source)
            draw.polygon([(22, 4), (27, 14), (28, 30), (36, 38), (24, 34), (12, 38), (20, 30), (19, 14)], fill=(58, 116, 160, 255))
            draw.ellipse((20, 15, 22, 17), fill=(8, 12, 18, 255))
            draw.ellipse((26, 15, 28, 17), fill=(8, 12, 18, 255))
            source_path = root / "source.png"
            source.save(source_path)
            sheet_path = root / "atlas.png"
            meta_path = root / "atlas.json"
            build_atlas(source_path, sheet_path, 64, 8, ["swim", "hit"], 36, 16, True, False, meta_path, None, 12, None)
            output = root / "inspection"
            result = subprocess.run(
                [sys.executable, str(ROOT / "scripts" / "inspect_atlas_playwright.py"),
                 "--sheet", str(sheet_path), "--meta", str(meta_path),
                 "--out-dir", str(output), "--samples", "4"],
                cwd=ROOT, capture_output=True, text=True, timeout=90,
            )
            self.assertEqual(result.returncode, 0, msg=f"stdout:\n{result.stdout}\nstderr:\n{result.stderr}")
            report = json.loads((output / "report.json").read_text())
            self.assertEqual(report["rows"], 2)
            self.assertEqual(len(report["screenshots"]), 8)
            self.assertEqual(report["failures"], [])
            self.assertTrue(all((output / name).is_file() for name in report["screenshots"]))


if __name__ == "__main__":
    unittest.main()
