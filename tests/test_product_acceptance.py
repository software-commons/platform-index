"""PI-001A consumer acceptance. Expected results come from the audit and cited rows."""
import unittest
from datetime import date, timedelta
from client import open_index
from platform_adapter import Platform, match
from commons_engine import DataError


class Acceptance(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = open_index()

    def test_version_partition(self):
        version = ["version", "versionAtLeast", "12"]
        branch = [["distribution", "eq", "Debian"], ["kind", "eq", "release"], version]
        windows = [["os", "eq", "Windows"]]
        reverse = Platform(self.app.engine, self.app.doc, self.app.profiles)
        reverse.records = dict(reversed(list(reverse.records.items())))
        for request in [[branch], [branch[::-1]], [[version], windows], [windows, [version]]]:
            filtered = self.app.run("filter", requirements=request)
            self.assertIn("pab32", filtered["satisfied"])
            self.assertIn("p018f", filtered["satisfied"])
            self.assertIn("p7ec1", filtered["contradicted" if len(request) == 1 else "satisfied"])
            self.assertEqual(filtered, reverse.filter_rows(request))
            for key in self.app.records:
                result = self.app.run("evaluate", id=key, requirements=request)
                self.assertIn(key, filtered[result["constraints"]["verdict"]])
        for literal in ("24H2", "10-rc", "01", "12..2", "12.1", "12\u0660"):
            self.assertIsNone(match(literal, "versionAtLeast", "12"))
            if literal != "12.1":
                with self.assertRaises(ValueError):
                    self.app.filter_rows([windows, [["version", "versionAtLeast", literal]]])
        self.assertTrue(match("10", "versionAtLeast", "9"))
        self.assertFalse(match("9", "versionAtLeast", "10"))

    def test_invalid_dates(self):
        for day in (19000229, 23000229, 20260230, 20250229, 21000229, 20260431,
                    20260001, 20260100, 20261301, 2026011, -20260101):
            raw = self.app.engine
            self.assertIsNone(raw.run("available", id="p7ec1", day=day)["value"])
            partition = raw.run("releasedBy", day=day)["value"]
            self.assertEqual(set(partition["unresolved"]), set(self.app.records))
            for operation, args in [("available", {"id": "p7ec1"}), ("releasedBy", {}),
                                    ("lifecycle", {"id": "pab32", "channel": "LTS"})]:
                with self.assertRaises(ValueError):
                    self.app.run(operation, day=day, **args)
        for field, bad in [("releaseDay", 20260230), ("endDay", 21000229),
                           ("releaseDay", True), ("endDay", "20260101"),
                           ("released", "2026-02-30"), ("supportEnd", "20260301"),
                           ("ltsScheduled", "2026-04-31"), ("ltsEnd", "2027-W06-1"),
                           ("ltsHandover", "2026-09-31")]:
            for operation, args in [("filter", {}), ("evaluate", {"id": "p7ec1"})]:
                with self.assertRaises((ValueError, DataError)):
                    self.app.run(operation, requirements=[[[field, "eq", bad]]], **args)
        for day in (20000101, 20000229, 20240229, 20280229, 21001231):
            self.assertIs(self.app.run("available", id="p7ec1", day=day)["value"], False)

    def test_extended_calendar(self):
        for day in (10000101, 19991231, 21010101, 24000229, 99991231):
            self.assertIsNone(self.app.engine.run("available", id="p7ec1", day=day)["value"])
            self.assertIs(self.app.lifecycle("p7ec1", day)["value"], False)
            group = "matched" if day >= 20241001 else "excluded"
            self.assertIn("p7ec1", self.app.run("releasedBy", day=day)["value"][group])
            self.assertEqual(self.app.assess("p7ec1", [[["releaseDay", "lt", day]]])
                             ["constraints"]["verdict"], "satisfied" if day > 20241001 else "contradicted")
        with self.assertRaises(ValueError):
            self.app.run("releasedBy", day=24000229, unexpected=1)

    def test_standard_boundaries(self):
        for key, start, end in [("pab32", "2023-06-10", "2026-07-11"),
                                ("p018f", "2025-08-09", "2028-08-09"),
                                ("pfe28", "2024-05-22", "2026-04-01"),
                                ("p7ec1", "2024-10-01", "2026-10-13")]:
            for bound in (start, end):
                for offset in (-1, 0, 1):
                    day = (date.fromisoformat(bound) + timedelta(days=offset)).isoformat()
                    n = int(day.replace("-", ""))
                    self.assertIs(self.app.lifecycle(key, n)["value"], start <= day <= end)
                    group = "matched" if day >= start else "excluded"
                    self.assertIn(key, self.app.run("releasedBy", day=n)["value"][group])

    def test_lts(self):
        for key, start, end in [("pab32", "2026-06-11", "2028-06-30"),
                                ("p018f", "2028-08-09", "2030-06-30")]:
            for boundary in (start, end, "2026-07-12", "2023-06-10"):
                for offset in (-1, 0, 1):
                    day = (date.fromisoformat(boundary) + timedelta(days=offset)).isoformat()
                    expected = "contradicted"
                    if start <= day <= end:
                        expected = "unknown" if key == "p018f" or day < "2026-07-12" else "satisfied"
                    result = self.app.lifecycle(key, int(day.replace("-", "")), "LTS", "amd64")
                    self.assertEqual(result["verdict"], expected)
        self.assertEqual(self.app.lifecycle("pab32", 20270101, "LTS", "mips")["verdict"], "contradicted")

    def test_result_edits_leave_facts_and_evidence_intact(self):
        app = open_index()
        result = app.lifecycle("pab32", 20270101, "LTS", "amd64")
        self.assertEqual(result["verdict"], "satisfied")
        result["eligiblePorts"].append("mips")
        self.assertEqual(app.lifecycle("pab32", 20270101, "LTS", "mips")["verdict"], "contradicted")
        request = [[["ltsPorts", "contains", "amd64"]]]

        def explain():
            return app.assess("pab32", request)["constraints"]["paths"][0]["constraints"][0]

        term = explain()
        source = term["evidence"][0]
        term["actual"].clear()
        term["evidence"].clear()
        self.assertEqual(explain()["verdict"], "satisfied")
        app.doc["evidence"][source]["status"] = "withdrawn"
        unavailable = explain()
        self.assertEqual(unavailable["verdict"], "unknown")
        self.assertIn(source, unavailable["evidence"])
        unavailable["evidence"].clear()
        self.assertEqual(explain()["reason"], "withdrawn")

    def test_complete_binary(self):
        target = "pc2c9"
        requirement = dict(isa="x86-64", os="Linux", abi="GNU/Linux x86-64 ELF64",
                           loader="/lib64/ld-linux-x86-64.so.2", library="glibc")
        def run(app, values):
            return app.assess(target, [[[k, "eq", v] for k, v in values.items()]])["constraints"]
        self.assertEqual(run(self.app, requirement)["verdict"], "satisfied")
        for field, wrong in zip(requirement, ["AArch64", "Windows", "Microsoft x64",
                                              "/lib/ld-musl-x86_64.so.1", "musl"]):
            r = run(self.app, {**requirement, field: wrong})
            failures = [c["field"] for c in r["paths"][0]["constraints"] if c["verdict"] == "contradicted"]
            self.assertEqual(failures, [field])
        from copy import deepcopy
        app = Platform(self.app.engine, self.app.doc, self.app.profiles)
        row = app.records[target] = deepcopy(app.records[target])
        row["facts"]["library"]["value"] = None
        self.assertEqual(run(app, requirement)["verdict"], "unknown")
        self.assertEqual(run(app, dict(requirement, abi="other"))["verdict"], "contradicted")

    def test_native_rehearsal(self):
        from rehearse import rehearse
        paths = rehearse(self.app)["nativeOnly"]
        for name, status, support in [("native", "satisfied", "satisfied"),
                                      ("emulated", "contradicted", "satisfied"),
                                      ("incomplete", "unknown", "unknown")]:
            self.assertEqual(paths[name]["constraints"]["verdict"], status)
            self.assertEqual(paths[name]["support"]["verdict"], support)
            self.assertEqual(paths[name]["userObservation"], "untested")
