import tempfile
import unittest
from pathlib import Path

from PIL import Image, ImageDraw, ImageChops

from scripts.make_sprite_sheet import (
    animate_frame,
    build_atlas,
    fit_sprite,
    remove_bg_and_dehalo,
)


class SpritePipelineTests(unittest.TestCase):
    def setUp(self):
        self.source = Image.new("RGBA", (32, 32), (255, 255, 255, 255))
        draw = ImageDraw.Draw(self.source)
        draw.rectangle((4, 4, 27, 27), fill=(60, 110, 155, 255))
        draw.rectangle((15, 12, 16, 14), fill=(255, 255, 255, 255))  # enclosed white marking

    def test_background_flood_fill_preserves_enclosed_matching_color(self):
        result = remove_bg_and_dehalo(self.source, tolerance=20)
        self.assertEqual(result.size, (24, 24))
        # White detail is enclosed by the colored silhouette and must remain.
        self.assertEqual(result.getpixel((12, 9)), (255, 255, 255, 255))
        self.assertEqual(result.getchannel("A").getbbox()[0], 0)

    def test_fit_returns_square_transparent_frame(self):
        result = fit_sprite(remove_bg_and_dehalo(self.source), 64, colors=16, outline=True)
        self.assertEqual(result.size, (64, 64))
        self.assertEqual(result.getpixel((0, 0))[3], 0)
        self.assertIsNotNone(result.getchannel("A").getbbox())

    def test_swim_frame_changes_body_and_remains_inside_frame(self):
        base = fit_sprite(remove_bg_and_dehalo(self.source), 64, colors=16)
        a = animate_frame(base, "swim", 0, 16)
        b = animate_frame(base, "swim", 8, 16)
        self.assertIsNotNone(ImageChops.difference(a, b).getbbox())
        self.assertEqual(a.size, (64, 64))
        self.assertEqual(b.size, (64, 64))

    def test_atlas_gif_and_metadata_are_valid(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / "raw.png"
            self.source.save(source)
            sheet = root / "atlas.png"
            gif = root / "preview.gif"
            meta = root / "atlas.json"
            build_atlas(source, sheet, 64, 8, ["swim", "idle"], 20, 16, True, False, meta, gif, 12, None)
            with Image.open(sheet) as png:
                self.assertEqual(png.size, (512, 128))
                self.assertEqual(png.mode, "RGBA")
            with Image.open(gif) as anim:
                self.assertEqual(anim.n_frames, 8)
                self.assertEqual(anim.info.get("duration"), 80)
            self.assertIn('"swim"', meta.read_text())


if __name__ == "__main__":
    unittest.main()
