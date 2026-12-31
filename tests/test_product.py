import copy
import json
import unittest
from pathlib import Path

from commons_engine import Engine, DataError
from build import ROOT, compile_index, read, encode, project
from client import open_index
from platform_adapter import group, match, paths, Platform

AWS = {"task.cpu": "ARM64", "task.os": "LINUX", "host.platform": "1.4.0", "host.zone": "use1-az1"}
MAC = {"host.os": "macOS", "host.cpu": "Apple silicon", "host.major": 26,
       "guest.cpu": "ARM", "guest.os": "Linux", "process.port": "x86_64", "process.mode": "translated"}


class Product(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = open_index()
        cls.issue = read(ROOT / "sces/publication.json")

    def test_projection(self):
        for name, data in compile_index(ROOT, self.issue).items():
            self.assertEqual((ROOT / name).read_bytes(), encode(data))
        for c in read(ROOT / "knowledge/cases.json"):
            r = self.app.run(c["operation"], **c["inputs"])
            self.assertEqual(c["expect"], {k: r[k] for k in c["expect"]})

    def test_interface(self):
        row = self.app.records["pe913"]
        wanted = [[k, "eq", row["facts"][k]["value"]] for k in ("isa", "os", "abi", "loader")]
        def verdict(terms):
            return self.app.assess("pe913", [terms])["constraints"]["verdict"]
        def mismatch(terms, field):
            wrong = [field, "eq", "other"]
            with self.assertRaisesRegex(ValueError, "impossible requirements for " + field):
                verdict(terms + [wrong])
            self.assertEqual(verdict([wrong if t[0] == field else t for t in terms]), "contradicted")
        self.assertEqual(verdict(wanted), "satisfied")
        for field in ("os", "abi", "loader"):
            mismatch(wanted, field)
        missing = wanted + [["library", "eq", "glibc"]]
        self.assertEqual(verdict(missing), "unknown")
        mismatch(missing, "abi")
        self.assertIn("pd900", self.app.filter_rows([[["library", "eq", "glibc"]]])["satisfied"])
        self.assertIn("pa480", self.app.filter_rows([[["library", "eq", "glibc"]]])["contradicted"])

    def test_aliases(self):
        for a, b in [("amd64", "x86_64"), ("arm64", "aarch64")]:
            self.assertEqual(self.app.resolve(a, "Debian"), self.app.resolve(b, "Alpine"))
            self.assertEqual(self.app.resolve(a, "Alpine"), [])
        self.assertEqual(self.app.run("resolve", name="Debian")["resolution"], "ambiguous")
        self.assertEqual(self.app.resolve("absent"), [])
        with self.assertRaises(ValueError):
            self.app.resolve("amd64", "elsewhere")
        with self.assertRaises(DataError):
            self.app.run("inspect", id="Debian")

    def test_aws(self):
        def evaluate(env):
            return self.app.assess("p4bb9", [[["taskCpu", "eq", "ARM64"]]], env, "succeeded")
        self.assertEqual(evaluate(AWS)["support"]["verdict"], "satisfied")
        for key in AWS:
            env = AWS.copy()
            del env[key]
            self.assertEqual(evaluate(env)["support"]["verdict"], "unknown")
        for key, value in zip(AWS, ("X86_64", "WINDOWS", "1.3.9", "use1-az3")):
            result = evaluate({**AWS, key: value})
            self.assertEqual(result["support"]["verdict"], "contradicted")
            self.assertEqual(result["userObservation"], "succeeded")
            self.assertEqual(result["constraints"]["verdict"], "satisfied")
        self.assertEqual(evaluate({"host.zone": "use1-az3"})["support"]["verdict"], "contradicted")

    def test_translation(self):
        def result(env):
            return self.app.assess("p3a42", [[["mode", "eq", "native"]]], env)
        self.assertEqual(result(MAC)["support"]["verdict"], "unknown")
        for major, flag, expected in [(12, True, "contradicted"), (13, True, "satisfied"),
                                      (26, False, "contradicted"), (27, False, "satisfied")]:
            r = result({**MAC, "host.major": major, "host.rosetta": flag})
            self.assertEqual(r["support"]["verdict"], expected)
            self.assertEqual(r["constraints"]["verdict"], "contradicted")
            self.assertEqual(r["userObservation"], "untested")
        for key in MAC:
            env = {**MAC, "host.rosetta": True}
            del env[key]
            self.assertEqual(result(env)["support"]["verdict"], "unknown")
        for key in ("guest.cpu", "host.cpu", "process.port", "process.mode"):
            self.assertEqual(result({**MAC, key: "reversed"})["support"]["verdict"], "contradicted")

    def test_lifecycle(self):
        for day, result in [(20240930, False), (20241001, True), (20261013, True), (20261014, False)]:
            self.assertIs(self.app.lifecycle("p7ec1", day)["value"], result)
        self.assertEqual(self.app.lifecycle("pab32", 20270101, "LTS", "amd64")["verdict"], "satisfied")
        self.assertEqual(self.app.lifecycle("pab32", 20280701, "LTS", "amd64")["verdict"], "contradicted")
        with self.assertRaises(ValueError):
            self.app.lifecycle("p7ec1", 20260230)
        self.assertTrue(match("10", "versionAtLeast", "9"))
        self.assertIsNone(match("9.1", "versionAtLeast", "9"))
        with self.assertRaises(ValueError):
            match("9", "versionAtLeast", "10-rc")

    def test_invalid(self):
        for key, kind in self.app.doc["schema"]["fields"].items():
            for bad in (None, "", " ", "unknown", "inapplicable", "n/a", {}, [], 1.25):
                with self.assertRaises((ValueError, DataError), msg=key):
                    self.app.assess("p4bb9", [[[key, "eq", bad]]])
        for bad in ("", "   ", None, "unknown", False, 0):
            with self.assertRaises((ValueError, DataError)):
                self.app.assess("p4bb9", [[["taskCpu", "eq", "ARM64"]]], {**AWS, "task.os": bad})
        self.assertTrue(match(False, "eq", False))
        self.assertFalse(match(False, "eq", True))
        self.assertTrue(match(0, "eq", 0))

    def test_eligibility(self):
        rich = read(ROOT / "export/platform.json")
        states = dict.fromkeys(rich["claims"], "supported")
        for cid in states:
            for status in ("unknown", "conflicting", "withdrawn", "insufficient"):
                doc = project(rich["entities"][::-1], rich["source"], rich["claims"], {**states, cid: status})
                app = Platform(Engine(doc), doc, self.app.profiles)
                row = app.records[rich["claims"][cid]["subject"]]
                for field in json.loads(rich["claims"][cid]["value"])["fields"]:
                    self.assertIsNone(app.fact(row, field)[0])
                if cid.startswith("c-p4bb9-"):
                    self.assertEqual(app.support(row, AWS)["verdict"], "unknown")
        self.assertEqual(project(rich["entities"][::-1], rich["source"], rich["claims"], states), self.app.doc)

    def test_graph(self):
        rich = read(ROOT / "export/platform.json")
        base = rich["entities"]
        claims = rich["claims"]
        def build():
            return project(base, rich["source"], claims, dict.fromkeys(claims, "supported"))
        def link(source, target):
            binding = next(e for e in base if e["id"] == source)["bindings"][0]
            binding["links"].append(dict(id=target, relation="successor"))
            claim = claims[binding["claim"]["id"]]
            claim["value"] = json.dumps({k: binding[k] for k in ("links", "fields", "aliases")})
        link("p018f", "p11cd")
        link("pfe28", "p11cd")
        engine = Engine(build())
        self.assertEqual(len(engine.run("predecessor", id="p11cd")["value"]), 2)
        self.assertEqual(len(engine.run("successor", id="pab32")["value"]), 1)
        link("p11cd", "pab32")
        with self.assertRaises(DataError):
            build()
        link("p11cd", "missing")
        with self.assertRaises(DataError):
            build()

    def test_boolean(self):
        for size in [255, 256, 257, 1024]:
            self.assertFalse(group("all", [None] * (size - 1) + [False]))
            self.assertTrue(group("any", [None] * (size - 1) + [True]))
        with self.assertRaises(ValueError):
            group("all", [True] * 1025)
        rules = [[["x", "eq", True]], [["y", "eq", True]]]
        for other, expected in [(None, "unknown"), (False, "contradicted"), (True, "satisfied")]:
            result = paths(rules, lambda k: (False if k == "x" else other, [], "guest", "missing"))
            self.assertEqual(result["verdict"], expected)
