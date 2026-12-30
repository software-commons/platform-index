"""Controlled challenges. All names and matrices here are synthetic."""
from datetime import datetime
import unittest

from commons_engine.algorithms import blocked_by
from platform_adapter import paths, match, group, matrix


def evaluate(values, branches, unavailable=()):
    def read(field):
        value = values.get(field)
        state = "missing"
        if field in unavailable:
            value, state = None, "withdrawn"
        if type(value) is tuple:
            value, state = None, "conflicting"
        return value, ["fixture-" + field], field.split(".")[0], state
    return paths([[[k, "eq", v] for k, v in row.items()] for row in branches], read)


class Challenges(unittest.TestCase):
    def test_interface(self):
        target = dict(isa="Q", os="A", abi="C", loader="D", library="L@2")
        self.assertEqual(evaluate(target, [target])["verdict"], "satisfied")
        for k in ("os", "abi", "loader", "library"):
            result = evaluate({**target, k: "other"}, [target])
            failed = [c["field"] for c in result["paths"][0]["constraints"] if c["verdict"] == "contradicted"]
            self.assertEqual(failed, [k])
        environment = target.copy()
        del environment["library"]
        self.assertEqual(evaluate(environment, [target])["verdict"], "unknown")
        environment["abi"] = "E"
        self.assertEqual(evaluate(environment, [target])["verdict"], "contradicted")

    def test_matrix(self):
        rows = [("A", "X"), ("B", "Y")]
        for pair in rows:
            self.assertEqual(matrix(pair, rows)["verdict"], "supported")
        pair = ("A", "Y")
        self.assertEqual(matrix(pair, rows)["verdict"], "unknown")
        self.assertEqual(matrix(pair, rows, [pair])["verdict"], "excluded")
        self.assertEqual(matrix(pair, rows, exhaustive=True)["verdict"], "excluded")
        self.assertEqual(matrix(pair, rows, exhaustive=True, applicable=False)["verdict"], "unknown")
        self.assertEqual(matrix(pair, rows + [pair], [pair])["verdict"], "conflicting")

    def test_matrix_iterators_and_malformed_rows(self):
        pair = ("A", "X")
        self.assertEqual(matrix(pair, iter([pair]), exhaustive=True)["verdict"], "supported")
        self.assertEqual(matrix(pair, [], iter([pair]))["verdict"], "excluded")
        self.assertEqual(matrix(pair, iter([pair]), iter([pair]))["verdict"], "conflicting")
        for bad in ("AX", {"A": 1, "X": 2}, ["A"], None):
            with self.assertRaises(ValueError):
                matrix(pair, iter([pair, bad]))
            with self.assertRaises(ValueError):
                matrix(pair, [pair], [bad])

    def test_execution(self):
        native = {"host.cpu": "Q", "host.kernel": "K", "process.cpu": "Q", "mode": "native"}
        translated = {"host.cpu": "Q", "host.kernel": "K", "process.cpu": "R",
                      "guest.cpu": "R", "enabled": True, "mode": "translated"}
        for case in (native, translated):
            self.assertEqual(evaluate(case, [case])["verdict"], "satisfied")
        self.assertEqual(evaluate(translated, [native])["verdict"], "contradicted")
        for key, value in [("guest.cpu", "Q"), ("mode", "emulated"), ("enabled", False),
                           ("host.cpu", "R")]:
            self.assertEqual(evaluate({**translated, key: value}, [translated])["verdict"], "contradicted")
        for key in ("guest.cpu", "host.kernel", "process.cpu", "enabled"):
            reduced = {**translated, "image": "R"}
            del reduced[key]
            self.assertEqual(evaluate(reduced, [native, translated])["verdict"], "unknown")
        self.assertEqual(evaluate(translated, [native, translated])["verdict"], "satisfied")

    def test_time(self):
        for n, expected in [(9, True), (10, False), (11, False)]:
            self.assertEqual(group("all", [match(n, "ge", 9), match(n, "lt", 11),
                                           match(n, "ne", 10)]), expected)
        self.assertTrue(match("9.2", "eq", "9.2"))
        self.assertFalse(match("9.3", "eq", "9.2"))
        for instant, plan, expected in [
            ("2029-12-31T23:59:59Z", None, True), ("2030-01-01T00:00:00Z", True, True),
            ("2030-01-01T00:00:01Z", False, False), ("2030-01-01T00:00:01Z", None, None),
            ("2031-01-01T00:00:00Z", True, False),
        ]:
            t = int(datetime.fromisoformat(instant).timestamp())
            start = int(datetime.fromisoformat("2030-01-01T00:00:00Z").timestamp())
            end = int(datetime.fromisoformat("2031-01-01T00:00:00Z").timestamp())
            extended = group("all", [match(t, "ge", start), match(t, "lt", end), plan])
            self.assertIs(group("any", [match(t, "lt", start), extended]), expected)

    def test_partial(self):
        wanted = dict(abi="C", feature=True, debug=False)
        self.assertEqual(evaluate(wanted, [wanted])["verdict"], "satisfied")
        for key in ("debug", "feature"):
            self.assertEqual(evaluate({**wanted, key: not wanted[key]}, [wanted])["verdict"], "contradicted")
        mixed = evaluate(dict(abi="D", debug=False), [wanted])
        self.assertEqual(mixed["verdict"], "contradicted")
        self.assertEqual(mixed["paths"][0]["constraints"][1]["reason"], "missing")
        conflict = evaluate({**wanted, "feature": (True, False)}, [wanted])
        self.assertEqual(conflict["verdict"], "unknown")
        self.assertEqual(conflict["paths"][0]["constraints"][1]["reason"], "conflicting")
        graph = {"decision": ["abi", "feature", "debug", "rule"], "note": ["decision"],
                 "abi": ["spec-pin"]}
        for key in ["rule", *wanted, "spec-pin"]:
            blocked = blocked_by(graph, [key])
            self.assertIn("note", blocked)
            self.assertNotIn("other", blocked)
        for key in wanted:
            self.assertEqual(evaluate(wanted, [wanted], [key])["verdict"], "unknown")
        self.assertFalse(blocked_by(graph, []))

    def test_consumers(self):
        from rehearse import rehearse
        from client import open_index
        result = rehearse(open_index())
        for key, status in zip(("match", "near-miss", "incomplete"), ("satisfied", "contradicted", "unknown")):
            case = result[key]
            self.assertEqual(case["runtime"]["support"], status)
            self.assertEqual(case["atlas"]["explanation"]["verdict"], status)
            self.assertEqual(case["integration"]["nativeOnly"], "unknown")
            self.assertEqual(case["observation"]["run"], "untested")
        self.assertEqual([r["windows"] for r in result["supportChange"]], [True, False])
        self.assertEqual([r["debian"] for r in result["supportChange"]], [True, True])

    def test_review_regressions(self):
        import io
        import contextlib
        from unittest.mock import patch
        from client import main, open_index
        with self.assertRaises(ValueError):
            open_index().lifecycle("24H2", 20261013)
        out = io.StringIO()
        with patch("sys.stdin") as stdin, contextlib.redirect_stdout(out):
            stdin.buffer = io.BytesIO(b"{}" + b" " * 1048575)
            self.assertEqual(main(["filter", "-"]), 1)
        self.assertIn("exceeds 1 MiB", out.getvalue())
        with self.assertRaises(ValueError):
            match("1.4.0", "versionAtLeast", "1.04.0")

    def test_extension(self):
        from build import ROOT, project, read
        from commons_engine import Engine
        import copy
        raw = read(ROOT / "export/platform.json")
        entity = copy.deepcopy(next(e for e in raw["entities"] if e["id"] == "pc410"))
        entity["id"] = "p0000"
        binding = entity["bindings"][0]
        claim = copy.deepcopy(raw["claims"][binding["claim"]["id"]])
        claim["subject"] = entity["id"]
        claim["id"] = binding["claim"]["id"] = "fixture-extension"
        raw["claims"][claim["id"]] = claim
        doc = project(raw["entities"] + [entity], raw["source"], raw["claims"],
                      dict.fromkeys(raw["claims"], "supported"))
        ops = doc["rules"]["operations"]
        ops["mobile"] = dict(ops["available"], inputs={},
                             expression={"eq": [{"field": "os"}, {"const": "iOS"}]})
        engine = Engine(doc)
        self.assertTrue(engine.run("mobile", id="p0000")["value"])
        self.assertEqual(engine.run("find", query="iOS 18")["value"], ["p0000", "pc410"])
