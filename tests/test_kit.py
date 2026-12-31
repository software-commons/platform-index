"""Check the input boundary and notices of a newly built internal kit."""
import hashlib
import json
from pathlib import Path
import stat
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch
import zipfile

from tools import package_kit


class KitNotices(unittest.TestCase):
    def test_reader_terms_are_separate(self):
        reader = {"LICENSE": b"Reader license\n", "NOTICE": b"Reader notice\n"}

        def reader_git(args):
            self.assertEqual(args[:4], ["git", "--no-replace-objects", "-C", "reader"])
            if args[4] == "ls-tree":
                self.assertIn("LICENSE", args)
                self.assertIn("NOTICE", args)
                return b"LICENSE\nNOTICE\n"
            self.assertEqual(args[4], "show")
            self.assertTrue(args[5].startswith(package_kit.PIN + ":"))
            return reader[args[5].split(":", 1)[1]]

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
                primary = json.loads(archive.read(package_kit.KNOWLEDGE))
                extra = json.loads(archive.read(package_kit.INVENTORY))
                self.assertEqual(len(primary), 223)
                self.assertEqual(len(extra), 81)
                self.assertFalse(primary.keys() & extra.keys())
                self.assertEqual({k: hashes[k] for k in primary | extra}, primary | extra)


class KitInputs(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.write("docs/guide.md", b"Example\n")
        self.write("knowledge/model.json", b"{}\n")
        self.write(package_kit.KNOWLEDGE, self.pins("knowledge/model.json"))
        self.write(package_kit.INVENTORY, self.pins(package_kit.KNOWLEDGE, "docs/guide.md"))

    def pins(self, *names):
        return json.dumps({name: hashlib.sha256((self.root / name).read_bytes()).hexdigest()
                           for name in names}).encode()

    def write(self, name, data):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)

    def test_extra_files_rejected_before_read_or_output(self):
        for name in ("docs/temporary.md", "research/v1/notes.jsonl",
                     "tests/test_product_scratch.py", "sces/advisories/withdrawn.json"):
            with self.subTest(name=name):
                self.write(name, b"sentinel")
                read = Path.read_bytes
                calls = []

                def record(path):
                    calls.append(path)
                    return read(path)

                output = self.root / "kit.zip"
                with patch.object(package_kit, "ROOT", self.root), patch.object(Path, "read_bytes", record):
                    with self.assertRaisesRegex(ValueError, "unexpected kit input"):
                        package_kit.build("reader", output)
                self.assertNotIn(self.root / name, calls)
                self.assertFalse(output.exists())
                (self.root / name).unlink()

    def test_both_inventories_and_missing_members(self):
        self.write("tools/__pycache__/client.pyc", b"ignored")
        self.assertEqual(len(package_kit.platform_files(self.root)), 4)
        for name in ("docs/guide.md", "knowledge/model.json", package_kit.KNOWLEDGE):
            with self.subTest(name=name):
                original = (self.root / name).read_bytes()
                self.write(name, original + b" ")
                with self.assertRaisesRegex(ValueError, "changed"):
                    package_kit.platform_files(self.root)
                (self.root / name).unlink()
                with self.assertRaisesRegex(ValueError, "missing"):
                    package_kit.platform_files(self.root)
                self.write(name, original)

    def test_repeated_names(self):
        value = b'"' + b'a' * 64 + b'"'
        with self.assertRaisesRegex(ValueError, "duplicate"):
            package_kit.inventory(b'{"X":' + value + b',"X":' + value + b'}')
        self.write(package_kit.INVENTORY,
                   self.pins(package_kit.KNOWLEDGE, "knowledge/model.json", "docs/guide.md"))
        with self.assertRaisesRegex(ValueError, "duplicate"):
            package_kit.platform_files(self.root)

    def test_invalid_inventory(self):
        for value in ([], {}, {"x": True}, {"x": "0" * 63}, {"x": "A" * 64}):
            with self.subTest(value=value):
                with self.assertRaisesRegex(ValueError, "invalid kit inventory"):
                    package_kit.inventory(json.dumps(value))

    def test_linked_inputs_are_not_followed(self):
        for mode, attributes in ((stat.S_IFLNK, 0), (stat.S_IFDIR, stat.FILE_ATTRIBUTE_REPARSE_POINT)):
            info = SimpleNamespace(st_mode=mode, st_file_attributes=attributes)
            with patch.object(Path, "lstat", return_value=info):
                with self.assertRaisesRegex(ValueError, "linked kit input"):
                    package_kit.platform_files(self.root)
