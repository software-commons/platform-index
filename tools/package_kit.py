"""Build an offline kit from the current checkout and pinned Engine source."""
import hashlib
import json
import subprocess
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PIN = "a86b40ced8a6c064b47033a14bcfcbd16f16a35f"


def build(reader, output):
    files = {}
    for folder in ("knowledge", "export", "schemas/domain", "registry", "research", "sces",
                   "docs", "tools", "tests"):
        for p in sorted((ROOT / folder).rglob("*")):
            if p.is_file() and p.suffix in (".json", ".jsonl", ".py", ".md"):
                files[p.relative_to(ROOT).as_posix()] = p.read_bytes()
    for path in ("README.md", "replay.py", "AGENTS.md", "LICENSE", "LICENSE-DATA", "NOTICE"):
        files[path] = (ROOT / path).read_bytes()
    git = ["git", "-C", reader]
    names = subprocess.check_output(git + ["ls-tree", "-r", "--name-only", PIN, "--",
                                          "commons_engine", "LICENSE", "NOTICE"]).decode().splitlines()
    for name in names:
        files["reader/" + name] = subprocess.check_output(git + ["show", PIN + ":" + name])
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
