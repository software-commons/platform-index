"""JSON-only offline entry point. Pass one operation and one JSON object."""
import hashlib
import json
import sys

from commons_engine import Engine, VERSION, DataError, UnsupportedOperation, parse
from build import ROOT, read
from platform_adapter import Platform


def open_index(root=ROOT):
    if VERSION != "1.1.1":
        raise ValueError("expected Commons Engine 1.1.1")
    manifest = read(root / "knowledge/inputs.json")
    selection = read(root / "sces/publication.json")
    if (root / "sces/advisories" / (selection["release"] + ".json")).exists():
        raise ValueError("withdrawn selection")
    if not {"knowledge/knowledge.json", "schemas/domain/profiles.json", "sces/publication.json"} <= manifest.keys():
        raise ValueError("incomplete manifest")
    for path, expected in manifest.items():
        resolved = (root / path).resolve()
        if not resolved.is_relative_to(root.resolve()):
            raise ValueError("invalid member")
        data = resolved.read_bytes()
        if hashlib.sha256(data).hexdigest() != expected:
            raise ValueError("changed candidate input " + path)
    doc = read(root / "knowledge/knowledge.json")
    engine = Engine(doc, sha256=manifest["knowledge/knowledge.json"])
    return Platform(engine, doc, read(root / "schemas/domain/profiles.json"))


def main(args):
    try:
        app = open_index()
        if not args:
            result = dict(common=app.engine.describe(), adapter=["resolve", "evaluate", "filter", "lifecycle"],
                          adapterRevision=app.revision, targets=app.profiles)
        else:
            operation, raw = args
            data = sys.stdin.buffer.read(1048577) if raw == "-" else raw.encode()
            if len(data) > 1048576:
                raise ValueError("query exceeds 1 MiB")
            inputs = parse(data)
            if not isinstance(inputs, dict):
                raise ValueError("expected a JSON object")
            result = app.run(operation, **inputs)
        reply = {"approval": "unqualified", "result": result}
        if args and args[0] in {"filter", "evaluate"}:
            reply["adapterRevision"] = app.revision
        print(json.dumps(reply, sort_keys=True))
    except (ValueError, TypeError, KeyError, OSError, DataError, UnsupportedOperation) as exc:
        print(json.dumps({"error": str(exc)}))
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
