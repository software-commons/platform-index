"""PI-001A consumer acceptance. Expected results come from the audit and cited rows."""
import unittest
from copy import deepcopy
from datetime import date, timedelta
from client import open_index
from platform_adapter import Platform, match
from build import POLICY
from commons_engine import DataError, Engine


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

    def test_impossible_paths_reject_the_entire_request_before_lookup(self):
        from unittest.mock import patch
        good = [["edition", "eq", "Home"]]
        bad = [
            [["channel", "eq", "Modern"], ["channel", "eq", "General Availability Channel"]],
            [["channel", "eq", "Modern"], ["channel", "ne", "Modern"]],
            [["rosetta", "ne", False], ["rosetta", "ne", True]],
            [["registerBits", "ge", 64], ["registerBits", "lt", 64]],
            [["registerBits", "lt", 1 - 2**53]],
            [["registerBits", "ge", 2**53 - 1], ["registerBits", "ne", 2**53 - 1]],
            [["releaseDay", "ge", 20230228], ["releaseDay", "lt", 20230301],
             ["released", "ne", "2023-02-28"]],
            [["supportEnd", "eq", "2026-10-13"], ["endDay", "lt", 20261013]],
            [["endDay", "ge", 99991231], ["endDay", "ne", 99991231]],
            [["ltsPorts", "eq", ["a", "b"]], ["ltsPorts", "eq", ["b", "a"]]],
            [["ltsPorts", "eq", ["a"]], ["ltsPorts", "contains", "b"]],
            [["version", "eq", "9.10"], ["version", "versionAtLeast", "10.1"]],
            [["version", "eq", "24H2"], ["version", "versionAtLeast", "12"]],
            [["libraryVersion", "versionAtLeast", "1"], ["libraryVersion", "versionAtLeast", "1.0"]],
            [["minimumPlatform", "versionAtLeast", "999999999.999999998"],
             ["minimumPlatform", "ne", "999999999.999999998"],
             ["minimumPlatform", "ne", "999999999.999999999"]],
        ]
        with patch.object(self.app, "fact", side_effect=AssertionError("read before validation")):
            for terms in bad:
                for request in ([terms], [good, terms], [terms[::-1], good]):
                    with self.subTest(request=request):
                        with self.assertRaisesRegex(ValueError, "impossible requirements"):
                            self.app.assess("p7ec1", request)
                        with self.assertRaisesRegex(ValueError, "impossible requirements"):
                            self.app.filter_rows(request)

    def test_repeatable_requirements_keep_order_and_independent_paths(self):
        term = ["channel", "eq", "Modern"]
        build = ["build", "eq", "26100.1742"]
        requests = [
            [term, term, ["channel", "ne", "other"]],
            [["channel", "ne", "Modern"]], [build, build],
            [["released", "eq", "2024-02-29"], ["releaseDay", "ge", 20240228],
             ["releaseDay", "lt", 20240301], ["releaseDay", "ne", 20240228]],
            [["rosetta", "ne", False], ["rosetta", "ne", False]],
            [["ltsPorts", "contains", "a"], ["ltsPorts", "contains", "b"], ["ltsPorts", "ne", ["a"]]],
            [["ltsPorts", "eq", ["b", "a"]], ["ltsPorts", "contains", "a"]],
            [["version", "versionAtLeast", "9"], ["version", "versionAtLeast", "10"]],
            [["version", "eq", "10.1"], ["version", "versionAtLeast", "9.10"]],
            [["version", "versionAtLeast", "999999999"], ["version", "ne", "999999999.0"]],
        ]
        decision = self.app.assess("p7ec1", requests)["constraints"]
        self.assertEqual(decision["verdict"], "satisfied")
        self.assertEqual([p["verdict"] for p in decision["paths"][:3]], ["unknown", "unknown", "satisfied"])
        self.assertEqual([[[t["field"], t["rule"], t["required"]] for t in p["constraints"]]
                          for p in decision["paths"]], requests)
        self.assertIn("p7ec1", self.app.filter_rows(requests)["satisfied"])
        self.assertEqual(self.app.assess("p7ec1", [[term] * 1024])["constraints"]["verdict"], "unknown")
        with self.assertRaisesRegex(ValueError, "channel in path 1024"):
            self.app.filter_rows([[build]] * 1023 + [[term, ["channel", "ne", "Modern"]]])

    def test_dynamic_cli_metadata_and_validation_errors(self):
        import contextlib
        import io
        import json
        from unittest.mock import patch
        import client
        for op, args in (("filter", {}), ("evaluate", {"id": "p7ec1"})):
            for other, code in (("eq", 0), ("ne", 1)):
                args["requirements"] = [[["channel", "eq", "Modern"], ["channel", other, "Modern"]]]
                out = io.StringIO()
                with patch.object(client, "open_index", return_value=self.app), contextlib.redirect_stdout(out):
                    self.assertEqual(client.main([op, json.dumps(args)]), code)
                reply = json.loads(out.getvalue())
                if code:
                    self.assertEqual(set(reply), {"error"})
                    self.assertIn("impossible requirements for channel", reply["error"])
                else:
                    self.assertEqual(reply, dict(approval="unqualified", adapterRevision=5,
                                                 result=self.app.run(op, **args)))

    def test_surrogates_in_any_path_reject_the_whole_python_request(self):
        from unittest.mock import patch
        good = [["edition", "eq", "Home"]]
        with patch.object(self.app, "fact", side_effect=AssertionError("read before validation")):
            for text in ("\ud800", "\udbff", "\udc00", "\udfff", "a\ud83d\ude00b"):
                for term in ([text, "eq", "Home"], ["edition", text, "Home"],
                             ["edition", "eq", text], ["edition", "ne", text],
                             ["channel", "ne", text], ["ltsPorts", "contains", text],
                             ["ltsPorts", "eq", ["amd64", text]], ["ltsPorts", "ne", [text]]):
                    with self.subTest(term=term):
                        with self.assertRaisesRegex(ValueError, "Unicode scalar"):
                            self.app.assess("p7ec1", [good, [term]])
                        with self.assertRaisesRegex(ValueError, "Unicode scalar"):
                            self.app.filter_rows([[term], good])

    def test_python_text_inputs_and_names(self):
        from platform_adapter import matrix, paths
        app = self.app
        for text in ("\ud800", "\udfff", "\ud83d\ude00"):
            for call, args in (
                    (app.resolve, (text,)), (app.resolve, ("amd64", text)),
                    (app.lifecycle, ("pab32", 20270101, "LTS", text)),
                    (app.run, (text,)), (app.support, (app.records["p4bb9"], {text: "ARM64"})),
                    (app.support, (app.records["p4bb9"], {"task.cpu": text})),
                    (paths, ([[[text, "eq", "a"]]], lambda _: ("a", [], "", ""))),
                    (matrix, (["a"], [["a"], [text]])),
                    (match, ([text], "contains", "a")), (match, (None, "ne", text))):
                with self.subTest(call=call, args=args), self.assertRaisesRegex(ValueError, "Unicode scalar"):
                    call(*args)
            with self.assertRaisesRegex(ValueError, "Unicode scalar"):
                app.run("evaluate", **{text: "p7ec1"})
            with self.assertRaisesRegex(ValueError, "Unicode scalar"):
                app.run("find", query=text)

    def test_scalar_boundaries_and_json_pairs(self):
        from commons_engine import parse
        scalar = "\U0001f600"
        self.assertEqual(parse(br'"\ud83d\ude00"'), scalar)
        for raw in (br'"\ud83d"', br'"\ude00"'):
            with self.assertRaises(DataError):
                parse(raw)
        texts = ["\ud7ff", "\ue000", "\U00010000", scalar, "\U0010ffff"]
        self.assertTrue(match(texts, "eq", texts.copy()))
        self.assertTrue(match(texts, "contains", scalar))
        self.assertFalse(match("\u00e9", "eq", "e\u0301"))
        terms = [["edition", "ne", scalar], ["ltsPorts", "ne", texts]]
        answer = self.app.assess("p7ec1", [terms])["constraints"]["paths"][0]["constraints"]
        self.assertEqual([t["required"] for t in answer], [scalar, texts])
        self.assertEqual([t["verdict"] for t in answer], ["satisfied", "unknown"])
        self.assertIn("p7ec1", self.app.filter_rows([terms])["unknown"])
        self.assertEqual(self.app.resolve(scalar), [])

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


class EvidenceBoundaries(unittest.TestCase):
    """Change only in-memory selections, rebuilding both reader views together."""

    states = ("withdrawn", "unknown", "insufficient", "conflicting", "inapplicable", "refuted")

    @classmethod
    def setUpClass(cls):
        cls.app = open_index()

    def variant(self, key, status):
        doc = deepcopy(self.app.doc)
        doc["evidence"][key]["status"] = status
        return Platform(Engine(doc), doc, self.app.profiles)

    def test_windows_channel_is_not_a_servicing_decision(self):
        app = self.app
        for op in ("eq", "ne"):
            for name in ("Modern", "General Availability Channel", "LTSC"):
                with self.subTest(op=op, name=name):
                    request = [[["channel", op, name]]]
                    answer = app.run("evaluate", id="p7ec1", requirements=request)
                    self.assertEqual(answer["constraints"]["verdict"], "unknown")
                    term = answer["constraints"]["paths"][0]["constraints"][0]
                    self.assertIsNone(term["actual"])
                    self.assertEqual(term["required"], name)
                    self.assertIn("servicing channel", term["reason"])
                    self.assertEqual(term["evidence"], ["c-p7ec1-win", "c-p7ec1-build", POLICY])
                    self.assertEqual(app.run("filter", requirements=request),
                                     dict(unknown=sorted(app.records), satisfied=[], contradicted=[]))
        with self.assertRaises(ValueError):
            app.assess("p7ec1", [[["channel", "eq", True]]])
        request = [[["channel", "eq", "Modern"]]]
        for claim in ("c-p7ec1-win", "c-p7ec1-build", POLICY):
            for state in self.states:
                blocked = self.variant(claim, state)
                term = blocked.assess("p7ec1", request)["constraints"]["paths"][0]["constraints"][0]
                self.assertIn(state, term["reason"])
                self.assertEqual(term["verdict"], "unknown")

    def test_windows_channel_independent_choices(self):
        channel = ["channel", "eq", "Modern"]
        build = ["build", "eq", "26100.1742"]
        wrong = ["edition", "eq", "Enterprise"]
        for request, expected in (([[channel, build]], "unknown"), ([[wrong, channel]], "contradicted"),
                                  ([[channel], [build]], "satisfied"), ([[wrong], [channel]], "unknown")):
            decision = self.app.assess("p7ec1", request)["constraints"]
            self.assertEqual(decision["verdict"], expected)
            self.assertIn("p7ec1", self.app.filter_rows(request)[expected])
        # A synthetic distinct binding stays comparable even with the identical spelling.
        doc = deepcopy(self.app.doc)
        row = next(r for r in doc["records"] if r["id"] == "p018f")
        row["facts"]["channel"] = dict(value="Modern", evidence=["c-p018f-trix"])
        app = Platform(Engine(doc), doc, self.app.profiles)
        self.assertEqual(app.filter_rows([[channel]])["satisfied"], ["p018f"])
        pair = app.run("compare", left="p018f", right="24H2")
        self.assertEqual(pair["value"]["channel"], dict(left="Modern", right=None, equal=None))
        # Do not silently transfer the hold to a distinct synthetic claim revision.
        doc["evidence"]["c-p7ec1-win"]["revision"] = "2"
        app = Platform(Engine(doc), doc, self.app.profiles)
        self.assertEqual(app.filter_rows([[channel]])["satisfied"], ["p018f", "p7ec1"])
        pair = dict(left="24H2", right="p018f")
        self.assertEqual(app.run("compare", **pair), app.engine.run("compare", **pair))

    def test_windows_channel_common_observation_and_adapter_comparison(self):
        app = self.app
        held = dict(id="p7ec1", field="channel")
        for name in ("p7ec1", "24h2", "Windows 11 Home 24H2"):
            result = app.run("inspect", id=name)
            self.assertEqual(result["value"]["facts"]["channel"],
                             dict(value="Modern", evidence=["c-p7ec1-win"]))
            self.assertIn("servicing channel", result["adapter"]["reason"])
            result = app.run("compare", left=name, right="p7ec1")
            self.assertEqual(result["adapter"]["revision"], 5)
            self.assertEqual(result["value"]["channel"], dict(left=None, right=None, equal=None))
            self.assertIs(result["value"]["build"]["equal"], True)
            self.assertEqual(result["unknown"].count(held), 1)
            self.assertEqual(result["status"], "unresolved")
            raw = app.engine.run("compare", left=name, right="p7ec1")
            self.assertEqual(raw["value"]["channel"], dict(left="Modern", right="Modern", equal=True))
            self.assertEqual(result["trace"], raw["trace"])
        for claim in ("c-p7ec1-win", "c-p7ec1-build", POLICY):
            app = self.variant(claim, "conflicting")
            pair = dict(left="p7ec1", right="p7ec1")
            self.assertEqual(app.run("compare", **pair), app.engine.run("compare", **pair))

    def test_policy_for_every_support_profile(self):
        positive = {
            "p78ec": {"host.os": "Windows", "host.cpu": "Arm64",
                      "process.port": "Arm64", "process.mode": "native"},
            "p366d": {"host.os": "Windows", "host.cpu": "Arm64", "host.release": "11",
                      "process.port": "x64", "process.mode": "emulated", "process.privilege": "user"},
            "p3a42": {"host.os": "macOS", "host.cpu": "Apple silicon", "host.major": 27,
                      "guest.cpu": "ARM", "guest.os": "Linux", "process.port": "x86_64",
                      "process.mode": "translated"},
            "p4bb9": {"task.cpu": "ARM64", "task.os": "LINUX",
                      "host.platform": "1.4.0", "host.zone": "use1-az1"},
        }
        self.assertEqual(set(positive), set(self.app.profiles["targets"]))
        for key, env in positive.items():
            self.assertEqual(self.app.support(self.app.records[key], env)["verdict"], "satisfied")
        requirement = [[["mode", "eq", "native"]]]
        for state in self.states:
            app = self.variant(POLICY, state)
            self.assertEqual(app.filter_rows(requirement)["unknown"], sorted(app.records))
            for key, env in positive.items():
                for supplied in (env, {}):
                    result = app.assess(key, requirement, supplied, "succeeded")
                    self.assertEqual(result["userObservation"], "succeeded")
                    self.assertEqual(result["deployment"], "unverified")
                    for part in ("constraints", "support"):
                        self.assertEqual(result[part]["verdict"], "unknown")
                        for path in result[part]["paths"]:
                            for term in path["constraints"]:
                                self.assertIn(POLICY, term["evidence"])
                                self.assertEqual(term["verdict"], "unknown")
                                self.assertIn(state, term["reason"])

    def test_policy_blocks_dates_ports_and_names(self):
        for state in self.states:
            app = self.variant(POLICY, state)
            for port in ("amd64", "mips", None):
                result = app.lifecycle("pab32", 20270101, "LTS", port)
                self.assertEqual(result["verdict"], "unknown")
                self.assertIn(POLICY, result["evidence"])
                self.assertIn(state, result["reason"])
                self.assertEqual(set(result["checks"].values()), {None})
            for day in (19991231, 20000229, 21001231, 21010101):
                for result in (app.lifecycle("pab32", day), app.run("releasedBy", day=day)):
                    self.assertIsNone(result["value"])
                    self.assertEqual(result["status"], "conflicting" if state == "conflicting" else "unresolved")
            for name, publisher in [("p7ec1", None), ("Debian", None), ("aarch64", "Alpine")]:
                with self.assertRaises(ValueError):
                    app.resolve(name, publisher)
            with self.assertRaises(ValueError):
                app.lifecycle("pab32", 19000229)

    def test_row_evidence_over_calendar_edges(self):
        dates = (19991231, 20000101, 20000229, 20260101, 21001231, 21010101)
        self.assertEqual(len(self.app.records), 21)
        claims = set()
        for key, row in self.app.records.items():
            for claim in row["evidence"]:
                claims.add(claim)
                for state in self.states:
                    app = self.variant(claim, state)
                    for day in dates:
                        result = app.run("available", id=key, day=day)
                        self.assertIsNone(result["value"], (claim, state, day))
                        self.assertEqual(result["status"], "conflicting" if state == "conflicting" else "unresolved")
                        groups = app.run("releasedBy", day=day)["value"]
                        self.assertIn(key, groups["unresolved"])
                    alternate = app.outside_calendar("available", id=key, day=20260101)
                    self.assertIsNone(alternate["value"])
                    self.assertIn(claim, alternate["evidence"])
                    self.assertIn(POLICY, alternate["evidence"])
                    for field in row["facts"]:
                        value, refs, _, reason = app.fact(app.records[key], field)
                        self.assertIsNone(value)
                        self.assertIn(claim, refs)
                        self.assertIn(state, reason)
        self.assertEqual(claims, set(self.app.doc["evidence"]) - {POLICY})
        self.assertEqual(len(claims), 37)

    def test_projection_cannot_turn_a_missing_alias_into_a_unique_match(self):
        from build import ROOT, project, read
        raw = read(ROOT / "export/platform.json")
        selected = dict.fromkeys(raw["claims"], "supported")
        for state in self.states:
            selected["c-pab32-book"] = state
            doc = project(raw["entities"], raw["source"], raw["claims"], selected)
            app = Platform(Engine(doc), doc, self.app.profiles)
            self.assertNotIn("Debian", app.records["pab32"]["aliases"])
            self.assertEqual(app.resolve("p018f"), ["p018f"])
            self.assertIs(app.run("available", id="p018f", day=20260101)["value"], True)
            self.assertEqual(app.resolve("amd64", "Debian"), ["p412a"])
            for operation, args in [
                ("resolve", dict(name="Debian")), ("find", dict(query="Debian")),
                ("inspect", dict(id="Debian")), ("compare", dict(left="p018f", right="Debian")),
                ("successor", dict(id="Debian")), ("predecessor", dict(id="Debian")),
                ("available", dict(id="Debian", day=20260101)),
                ("available", dict(id="Debian", day=21010101)),
            ]:
                with self.assertRaisesRegex(ValueError, "incomplete name inventory"):
                    app.run(operation, **args)

    def test_distinguish_lost_binding_and_distribution_exclusion(self):
        request = [[["distribution", "eq", "Debian"]]]
        self.assertIn("p7ec1", self.app.filter_rows(request)["contradicted"])
        self.assertGreater(len(self.app.resolve("Debian")), 1)
        for state in self.states:
            app = self.variant("c-p7ec1-build", state)
            part = app.filter_rows(request)
            self.assertIn("p7ec1", part["unknown"])
            self.assertIn("pab32", part["satisfied"])
            self.assertIs(app.lifecycle("p018f", 20260101)["value"], True)
            self.assertEqual(app.lifecycle("pab32", 20270101, "LTS", "amd64")["verdict"], "satisfied")
            self.assertEqual(app.resolve("aarch64", "Alpine"), ["p15c4"])
            with self.assertRaises(ValueError):
                app.resolve("p7ec1")
            app = self.variant("c-p15c4-alang", state)
            with self.assertRaises(ValueError):
                app.resolve("aarch64", "Alpine")
            app = self.variant("c-pab32-handover", state)
            with self.assertRaises(ValueError):
                app.resolve("Debian")
            for day in (20260610, 20260611, 20260712, 20270101, 20280701):
                self.assertEqual(app.lifecycle("pab32", day, "LTS", "amd64")["verdict"], "unknown")
