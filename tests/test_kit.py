"""Check the notices carried by a newly built internal kit."""
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import zipfile

from tools import package_kit


class KitNotices(unittest.TestCase):
    def test_reader_terms_are_separate(self):
        reader = {"LICENSE": b"Reader license\n", "NOTICE": b"Reader notice\n"}

        def reader_git(args):
            if args[3] == "ls-tree":
                self.assertIn("LICENSE", args)
                self.assertIn("NOTICE", args)
                return b"LICENSE\nNOTICE\n"
            self.assertEqual(args[3], "show")
            self.assertTrue(args[4].startswith(package_kit.PIN + ":"))
            return reader[args[4].split(":", 1)[1]]

        expected = {"reader/" + name: data for name, data in reader.items()}
        for name in ("LICENSE", "LICENSE-DATA", "NOTICE"):
            expected[name] = (package_kit.ROOT / name).read_bytes()
            self.assertTrue(expected[name].strip())
        with tempfile.TemporaryDirectory() as temp:
            output = Path(temp) / "kit.zip"
            with patch.object(package_kit.subprocess, "check_output", side_effect=reader_git):
                package_kit.build("reader", output)
            with zipfile.ZipFile(output) as archive:
                hashes = json.loads(archive.read("checksums.json"))
                self.assertCountEqual(archive.namelist(), [*hashes, "checksums.json"])
                for path, data in expected.items():
                    self.assertEqual(archive.read(path), data)
                    self.assertEqual(hashes[path], hashlib.sha256(data).hexdigest())
