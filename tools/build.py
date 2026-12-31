"""Deterministic SCIRS projection and per-binding export."""
from calendar import monthrange
import argparse
import json
import re
from datetime import date
from pathlib import Path

from commons_engine import Engine
from commons_engine.algorithms import dependency_order
from commons_engine.expressions import type_of

ROOT = Path(__file__).resolve().parents[1]
POLICY = "platform-policy"
MISSING = {"", "unknown", "unavailable", "n/a", "null", "inapplicable", "untested"}
SURROGATE = re.compile(r"[\ud800-\udfff]")


def encode(obj):
    return (json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(",", ":"),
                       allow_nan=False) + "\n").encode()


def unique(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("duplicate object member")
    return result


def read(path):
    return json.loads(path.read_bytes(), object_pairs_hook=unique)


def check_text(text):
    # In a Python str, even adjacent high and low surrogates are separate code points.
    if type(text) is not str or SURROGATE.search(text):
        raise ValueError("expected Unicode scalar text")


def check(value):
    kind = type_of(value)
    for text in value if kind == "strings" else [value]:
        if isinstance(text, str):
            check_text(text)
            if text.strip().casefold() in MISSING or text != text.strip():
                raise ValueError("unavailable literal")
    if value == []:
        raise ValueError("empty array")
    return kind


def valid_calendar():
    """Compile closed month intervals to lazy decisions using only contract 1.0."""
    day = {"input": "day"}
    months = [(year * 10000 + month * 100 + 1,
               year * 10000 + month * 100 + monthrange(year, month)[1])
              for year in range(2000, 2101) for month in range(1, 13)]

    def tree(rows):
        if len(rows) == 1:
            start, end = rows[0]
            return {"all": [{"lte": [{"const": start}, day]}, {"lte": [day, {"const": end}]}]}
        mid = len(rows) // 2
        return {"if": [{"lt": [day, {"const": rows[mid][0]}]}, tree(rows[:mid]), tree(rows[mid:])]}

    return tree(months)


def calendar_guard(expression):
    # Invalid days must never produce a decision, including a negative one.
    return {"if": [valid_calendar(), expression, {"field": "invalidCalendar"}]}


def project(entities, source, claims, selected):
    ledger = {POLICY: dict(status="policy", revision="1", locator="docs/operations.md")}
    rows = {}
    schema = {"invalidCalendar": "boolean", "kind": "string", "releaseDay": "integer", "endDay": "integer"}
    graph = {}
    for entity in sorted(entities, key=lambda e: e["id"]):
        key = entity["id"]
        if key in rows or not re.fullmatch("p[0-9a-f]{4,32}", key):
            raise ValueError("invalid or duplicate identity")
        graph[key] = []
        facts = {"kind": dict(value=entity["kind"], evidence=[POLICY])}
        row = rows[key] = dict(id=key, label=entity["label"], aliases=[], facts=facts,
                               links=[], evidence=[])
        for binding in sorted(entity["bindings"], key=lambda b: b["claim"]["id"]):
            ref = binding["claim"]
            cid = ref["id"]
            claim = claims[cid]
            payload = {k: binding[k] for k in ("fields", "links", "aliases")}
            if (claim["subject"] != key or claim["scope"] != binding["scope"]
                    or json.loads(claim["value"]) != payload or cid in ledger
                    or any(claim[k] != ref[k] for k in ("kind", "id", "revision"))
                    or not claim["statement"].startswith(entity["label"] + " / ")):
                raise ValueError("binding mismatch " + cid)
            state = selected.get(cid, "unknown")
            ledger[cid] = dict(status=state, revision=str(ref["revision"]), locator="sces:claim/" + cid)
            row["evidence"].append(cid)
            if state == "supported":
                row["aliases"].extend(binding["aliases"])
            fields = dict(binding["fields"])
            for raw, day in (("released", "releaseDay"), ("supportEnd", "endDay")):
                if raw in fields:
                    fields[day] = int(date.fromisoformat(fields[raw]).strftime("%Y%m%d"))
            for field, value in fields.items():
                if field == "invalidCalendar":
                    raise ValueError("reserved calendar field")
                kind = check(value)
                if schema.setdefault(field, kind) != kind or field in facts:
                    raise ValueError("inconsistent or duplicate field " + field)
                facts[field] = dict(value=value if state == "supported" else None, evidence=[cid])
            for link in binding["links"]:
                if link["relation"] != "successor":
                    raise ValueError("undeclared relation")
                graph[key].append(link["id"])
                if state == "supported":
                    row["links"].append(dict(link, evidence=[cid]))
        row["aliases"] = sorted(set(row["aliases"]))
    dependency_order(graph)
    for key, row in rows.items():
        for name in schema:
            row["facts"].setdefault(name, dict(value=None, evidence=[POLICY]))
        for link in list(row["links"]):
            if link["relation"] == "successor":
                rows[link["id"]]["links"].append(dict(relation="predecessor", id=key,
                                                      evidence=link["evidence"]))
    ops = {}

    def operation(name, kind, explanation, **extra):
        ops[name] = dict(kind=kind, evidence=[POLICY], explanation=explanation, **extra)

    operation("inspect", "get", "Exact identity or unique label. Inspect field evidence individually.")
    operation("find", "search", "Literal substring discovery across names, IDs and aliases.")
    operation("compare", "compare", "Compare typed fields. Missing values cannot establish equality.",
              fields=sorted(schema))
    for relation in ("successor", "predecessor"):
        operation(relation, "traverse", "Direct " + relation + " links only.", relation=relation)
    since = {"lte": [{"field": "releaseDay"}, {"input": "day"}]}
    operation("releasedBy", "filter", "Released by inclusive YYYYMMDD, years 2000 through 2100.",
              inputs={"day": "integer"}, expression=calendar_guard(since))
    operation("available", "rule", "Within the standard support interval. Years 2000 through 2100. Excludes extensions.",
              inputs={"day": "integer"}, output="boolean",
              expression=calendar_guard({"all": [since, {"lte": [{"input": "day"}, {"field": "endDay"}]}]}))
    doc = dict(contract="software-commons/1.0", dataset="platform-index", edition="1.1.0",
               source=source, requires=sorted({op["kind"] for op in ops.values()}),
               schema=dict(id="platform/fields", edition="1.1.0", fields=schema),
               coverage=dict(scope="PI-001 release, interface and execution context inventory",
                             limitations=["Open world. Consult rich bindings for scope and exceptions."],
                             exclusions={"rank": "No universal preference", "install": "No run assurance",
                                         "compose": "Application responsibility"}),
               rules=dict(edition="1.1.0", operations=ops), evidence=ledger, records=list(rows.values()))
    Engine(doc)
    return doc


def compile_index(root, selection):
    entities, claims = [], {}
    for path in sorted((root / "registry/entities").glob("*/*.json")):
        entity = read(path)
        key = entity["id"]
        if path.parent.name != key[1:3] or path.stem != key:
            raise ValueError("misplaced identity")
        entities.append(entity)
        for binding in entity["bindings"]:
            ref = binding["claim"]
            name = f"{ref['id']}--{ref['revision']}.json"
            claims[ref["id"]] = read(root / "sces/records/claim" / name)
    selected = {r["id"]: "supported" for r in selection["claims"]
                if r["id"] in claims and claims[r["id"]]["revision"] == r["revision"]}
    if len(selected) != len(selection["claims"]):
        raise ValueError("unknown selection member")
    doc = project(entities, selection["source_commit"], claims, selected)
    return {"knowledge/knowledge.json": doc,
            "export/platform.json": dict(source=doc["source"], entities=entities, claims=claims,
                                         ledger=doc["evidence"], schema="1.1.0")}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    selection = read(ROOT / "sces/publication.json")
    for name, data in compile_index(ROOT, selection).items():
        path = ROOT / name
        if args.check:
            if path.read_bytes() != encode(data):
                raise ValueError("stale output " + name)
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(encode(data))


if __name__ == "__main__":
    main()
