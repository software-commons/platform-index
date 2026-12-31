"""Build an offline kit from reviewed Platform inputs and pinned Engine source."""
import hashlib
import json
import re
import stat
import subprocess
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PIN = "a86b40ced8a6c064b47033a14bcfcbd16f16a35f"
READER_FILES = (
    "LICENSE", "NOTICE",
    "commons_engine/__init__.py", "commons_engine/__main__.py",
    "commons_engine/algorithms.py", "commons_engine/definitions.py",
    "commons_engine/expressions.py", "commons_engine/package.py",
    "commons_engine/runtime.py",
)
INVENTORY = "tools/kit-inputs.json"
KNOWLEDGE = "knowledge/inputs.json"
FOLDERS = {"knowledge", "export", "schemas", "registry", "research", "sces",
           "docs", "tools", "tests"}
TOP = {"README.md", "replay.py", "AGENTS.md", "LICENSE", "LICENSE-DATA", "NOTICE"}


def candidates(root, folder):
    """Collect actual names before reading any candidate contents."""
    for path in folder.iterdir():
        if folder == root and path.name not in FOLDERS | TOP:
            continue
        if folder == root / "schemas" and path.name != "domain":
            continue
        info = path.lstat()
        if (stat.S_ISLNK(info.st_mode) or
                getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT):
            raise ValueError("linked kit input")
        if stat.S_ISDIR(info.st_mode):
            yield from candidates(root, path)
        elif not stat.S_ISREG(info.st_mode):
            raise ValueError("nonregular kit input")
        elif folder == root or path.suffix in {".json", ".jsonl", ".py", ".md"}:
            yield path.relative_to(root).as_posix(), path


def inventory(data):
    def unique(pairs):
        result = dict(pairs)
        if len(result) != len(pairs):
            raise ValueError("duplicate kit input")
        return result

    entries = json.loads(data, object_pairs_hook=unique)
    if not isinstance(entries, dict) or not entries or not all(
            isinstance(value, str) and re.fullmatch("[0-9a-f]{64}", value)
            for value in entries.values()):
        raise ValueError("invalid kit inventory")
    return entries


def platform_files(root):
    paths = dict(candidates(root, root))
    if INVENTORY not in paths or KNOWLEDGE not in paths:
        raise ValueError("missing kit inventory")
    files = {INVENTORY: paths.pop(INVENTORY).read_bytes()}
    remaining = inventory(files[INVENTORY])
    files[KNOWLEDGE] = paths[KNOWLEDGE].read_bytes()
    if hashlib.sha256(files[KNOWLEDGE]).hexdigest() != remaining.get(KNOWLEDGE):
        raise ValueError("changed knowledge inventory")
    known = inventory(files[KNOWLEDGE])
    if known.keys() & remaining.keys():
        raise ValueError("duplicate kit input")
    expected = known | remaining
    if expected.keys() != paths.keys():
        raise ValueError("missing or unexpected kit input")
    for name, path in paths.items():
        if name != KNOWLEDGE:
            files[name] = path.read_bytes()
        if hashlib.sha256(files[name]).hexdigest() != expected[name]:
            raise ValueError("changed kit input " + name)
    return files


def build(reader, output):
    files = platform_files(ROOT)
    git = ["git", "--no-replace-objects", "-C", reader]
    for name in READER_FILES:
        data = subprocess.check_output(git + ["show", PIN + ":" + name])
        if not data:
            raise ValueError("empty reader file " + name)
        files["reader/" + name] = data
    checks = {k: hashlib.sha256(v).hexdigest() for k, v in files.items()}
    files["checksums.json"] = (json.dumps(checks, sort_keys=True, indent=2) + "\n").encode()
    with zipfile.ZipFile(output, "w") as archive:
        for name, data in sorted(files.items()):
            info = zipfile.ZipInfo(name, (2026, 12, 29, 0, 0, 0))
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            archive.writestr(info, data, compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)
    print(hashlib.sha256(Path(output).read_bytes()).hexdigest())


if __name__ == "__main__":
    build(*sys.argv[1:])
