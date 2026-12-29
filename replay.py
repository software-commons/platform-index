"""Offline kit entry point. Run with python -I -B replay.py."""
import hashlib
import json
import sys
import unittest
from pathlib import Path


def replay():
    root = Path(__file__).resolve().parent
    checks = json.loads((root / "checksums.json").read_bytes())
    actual = {p.relative_to(root).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
              for p in root.rglob("*") if p.is_file() and p != root / "checksums.json"}
    if checks != actual:
        raise SystemExit("Kit checksum or member mismatch")
    sys.path[:0] = [str(root / "reader"), str(root / "tools")]
    import client
    if sys.argv[1:] == ["rehearse"]:
        from rehearse import rehearse
        print(json.dumps(rehearse(client.open_index()), sort_keys=True))
        return 0
    if len(sys.argv) > 1:
        return client.main(sys.argv[1:])
    tests = unittest.defaultTestLoader.discover(str(root / "tests"), pattern="test_product*.py")
    if not tests.countTestCases():
        raise SystemExit("No product tests")
    return int(not unittest.TextTestRunner(verbosity=2).run(tests).wasSuccessful())


if __name__ == "__main__":
    sys.exit(replay())
