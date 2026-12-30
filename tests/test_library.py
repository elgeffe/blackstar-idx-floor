import json
import pathlib
import sys
import tempfile
import unittest
from unittest import mock

sys.path[:0] = [str(pathlib.Path(__file__).parent), str(pathlib.Path(__file__).parents[1] / "skills/blackstar-idx-floor-setup/scripts")]
import amp
import library
from test_amp import FakeDevice


class LibraryTest(unittest.TestCase):
    def test_every_file_is_valid(self):
        for folder in [p for p in library.ROOT.iterdir() if p.is_dir()]:
            info = json.loads((folder / "metadata.json").read_text(encoding="utf-8"))
            self.assertTrue(all(info[k] for k in ("name", "make", "model", "kind", "bank")), folder.name)
            files = {f.stem for f in folder.glob("*.json")} - {"metadata"}
            self.assertEqual(sorted(info["bank"]), sorted(files), folder.name)
            for s in info["bank"]:
                with self.subTest(sound=f"{folder.name}/{s}"):
                    d = library.sound(f"{folder.name}/{s}")
                    self.assertTrue(1 <= len(d["patch_name"]) <= 21 and d["patch_name"].isascii())
                    self.assertTrue(d["sound"] and d["instrument_settings"] and d["test_line"]["bpm"] and d["test_line"]["tab"])
                    if "capture" in d:
                        self.assertEqual(set(d["capture"]), {"title", "creator", "version", "model_id", "url"})
                        self.assertNotIn("voice", d["settings"])
                    else:
                        self.assertIn("voice", d["settings"])
                    amp.encode(d["settings"], [amp.CAPTURE if "capture" in d else 0] + [0] * 59)

    def test_apply(self):
        dev = FakeDevice()
        x = amp.Amp(dev)
        with mock.patch("amp.time.sleep"):
            with self.assertRaisesRegex(ValueError, "load the capture in Architect first"):
                library.apply(x, "ibanez-artcore-expressionist-af95/warm-jazz")
            self.assertEqual(dev.v[:55], [0] * 55)
            dev.v[:50] = [amp.CAPTURE] + [50] * 49  # a new capture sets the knobs to 50
            with self.assertRaisesRegex(ValueError, "volume would jump"):
                library.apply(x, "ibanez-artcore-expressionist-af95/warm-jazz")
            r = library.apply(x, "ibanez-artcore-expressionist-af95/warm-jazz", force=True)
        self.assertTrue(r["verified"])
        self.assertEqual([r["live"][k] for k in ("volume", "bass", "middle", "treble")], [75, 37, 66, 44])
        self.assertIn("756221", r["check_capture"])

    def test_unknown_sound(self):
        for bad in ("nope/nope", "../patches/default-fw1.2.2", "ibanez-artcore-expressionist-af95/metadata", "ibanez-artcore-expressionist-af95"):
            with self.assertRaisesRegex(ValueError, "available: ibanez-artcore-expressionist-af95/warm-jazz"):
                library.sound(bad)

    def test_new_instrument_needs_no_code(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            (root / "my-bass").mkdir()
            (root / "my-bass/metadata.json").write_text('{"name": "My bass", "bank": ["thump"]}')
            (root / "my-bass/thump.json").write_text('{"sound": "Thump", "patch_name": "THUMP"}')
            self.assertEqual(library.sounds(root), {"My bass": {"my-bass/thump": {"sound": "Thump", "patch_name": "THUMP", "capture": None}}})


if __name__ == "__main__":
    unittest.main()
