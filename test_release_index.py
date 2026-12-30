from base64 import b64decode
import hashlib
import json
from pathlib import Path
import struct
import sys
import unittest
from zipfile import ZipFile

import release_index

RELEASE = Path("dist")


class ReleaseIndexTests(unittest.TestCase):
    def test_catalog_matches_release(self):
        raw = (RELEASE / "index.json").read_bytes()
        self.assertLessEqual(len(raw), 1024 * 1024)
        index = json.loads(raw.decode("utf-8"))
        self.assertEqual(set(index), {"schema", "version", "packs"})
        self.assertEqual(index["schema"], 1)
        hashes = release_index.checksums(RELEASE)
        self.assertEqual([pack["slug"] for pack in index["packs"]], ["arcticons", "lawnicons", "circo"])
        self.assertCountEqual([pack["slug"] for pack in index["packs"]], list(hashes))
        for pack in index["packs"]:
            slug = pack["slug"]
            with self.subTest(slug=slug):
                self.assertEqual(
                    set(pack),
                    {
                        "slug",
                        "name",
                        "author",
                        "license",
                        "iconCount",
                        "size",
                        "sha256",
                        "ids",
                        "samples",
                    },
                )
                path = RELEASE / f"{slug}.luceplugin"
                self.assertEqual(pack["size"], path.stat().st_size)
                self.assertEqual(pack["sha256"], hashes[slug])
                self.assertEqual(pack["sha256"], hashlib.sha256(path.read_bytes()).hexdigest())
                with ZipFile(path) as archive:
                    plugin = json.loads(archive.read("plugin.json"))
                    manifest = json.loads(archive.read("manifest.json"))
                    self.assertEqual(index["version"], plugin["version"])
                    self.assertEqual(pack["name"], manifest["name"])
                    self.assertIn(pack["author"], archive.read("AUTHORS.txt").decode())
                    self.assertEqual(
                        archive.read("NOTICE.txt").decode().splitlines()[0],
                        f"{pack['name']} · {pack['license']}",
                    )
                    self.assertTrue(0 < len(pack["author"]) <= 120)
                    self.assertTrue(0 < len(pack["license"]) <= 60)
                    self.assertCountEqual(pack["ids"], list(manifest["icons"]))
                    self.assertEqual(pack["iconCount"], len(set(manifest["icons"].values())))
                self.assertEqual(len(pack["samples"]), 6)
                self.assertEqual(len({json.dumps(s, sort_keys=True) for s in pack["samples"]}), 6)
                for sample in pack["samples"]:
                    if isinstance(sample, str):
                        self.assert_png(sample)
                    else:
                        self.assertLessEqual(set(sample), {"light", "dark", "tint"})
                        self.assertTrue("dark" in sample or "tint" in sample)
                        self.assert_png(sample["light"])
                        if "dark" in sample:
                            self.assert_png(sample["dark"])
                            self.assertNotEqual(sample["dark"], sample["light"])
                        if "tint" in sample:
                            self.assertRegex(sample["tint"], r"^(foreground|accent|#[0-9a-f]{6})$")

    def assert_png(self, url):
        prefix, data = url.split(",", 1)
        self.assertEqual(prefix, "data:image/png;base64")
        png = b64decode(data, validate=True)
        self.assertLessEqual(len(png), 32 * 1024)
        self.assertTrue(png.startswith(b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR"))
        self.assertEqual(struct.unpack_from(">IIBB", png, 16), (96, 96, 8, 6))
        self.assertNotIn(b"acTL", png[: png.index(b"IDAT")])

    def test_line_and_solid_artwork(self):
        index = json.loads((RELEASE / "index.json").read_bytes())
        shared = set(index["packs"][0]["ids"])
        apps = {key for key in shared if not key.startswith(("Folder.", "Drive.", "Shell.", "File."))}
        self.assertGreaterEqual(len(apps), 500)
        self.assertTrue({"Shell.RecycleBin", "Drive.System", "Folder.Downloads", "File.PDF"} <= shared)
        self.assertNotIn("Shell.Program", shared)
        for pack in index["packs"]:
            slug = pack["slug"]
            with self.subTest(slug=slug), ZipFile(RELEASE / f"{slug}.luceplugin") as archive:
                manifest = json.loads(archive.read("manifest.json"))
                icons = manifest["icons"]
                self.assertEqual(set(icons), shared)
                self.assertEqual(len({icons[key] for key in apps}), len(apps))
                if slug == "circo":
                    self.assertNotIn("tint", manifest)
                    self.assertIn("unmatched", manifest)
                else:
                    self.assertEqual(manifest["tint"], "foreground")

    def test_checksum_mismatch_stops_before_rendering(self):
        with self.assertRaisesRegex(ValueError, "SHA-256 mismatch"):
            release_index.read_pack(RELEASE, "arcticons", "0" * 64)

    def test_sample_selection_prefers_distinct_images(self):
        icons = {"A.Other": "other.png", "Tencent.QQ": "shared.png", "Tencent.WeChat": "shared.png"}
        self.assertEqual(
            release_index.sample_paths({"icons": icons}),
            [("shared.png", "shared.png", "none"), ("other.png", "other.png", "none")],
        )

    def test_mode_fallback_and_per_icon_tint(self):
        manifest = {
            "icons": {"A.One": "base", "A.Two": "base", "A.Three": "base", "A.Zero": "base"},
            "tint": "foreground",
            "variants": {
                "a.one": {"light": "sun", "tint": "none"},
                "A.Two": {"dark": "moon", "tint": "accent"},
                "A.Three": {"light": "a", "dark": "b", "tint": "#AB12cd"},
            },
        }
        self.assertCountEqual(
            release_index.sample_paths(manifest),
            [
                ("sun", "base", "none"),
                ("base", "moon", "accent"),
                ("a", "b", "#ab12cd"),
                ("base", "base", "foreground"),
            ],
        )

    def test_mixed_pack_includes_late_foreground_icon(self):
        icons = {key: key for key in release_index.PREFERRED}
        variants = {
            "Mozilla.Firefox": {"dark": "fox"},
            "Telegram.Telegram": {"tint": "accent"},
            "Microsoft.Clock": {"tint": "foreground"},
        }
        samples = release_index.sample_paths({"icons": icons, "variants": variants})
        self.assertEqual(len(samples), 6)
        self.assertEqual(
            samples[-3:],
            [
                ("Mozilla.Firefox", "fox", "none"),
                ("Telegram.Telegram", "Telegram.Telegram", "accent"),
                ("Microsoft.Clock", "Microsoft.Clock", "foreground"),
            ],
        )

    def test_representative_variants_keep_preferred_order(self):
        icons = {key: key for key in release_index.PREFERRED}
        variants = {"Mozilla.Firefox": {"dark": "fox"}, "Telegram.Telegram": {"tint": "accent"}}
        samples = release_index.sample_paths({"icons": icons, "variants": variants})
        self.assertEqual(
            [light for light, _, _ in samples], [*release_index.PREFERRED[:4], *variants]
        )


if __name__ == "__main__":
    if len(sys.argv) > 1:
        RELEASE = Path(sys.argv.pop(1))
    unittest.main()
