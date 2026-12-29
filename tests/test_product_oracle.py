"""Additional checks for frozen prompts. Synthetic changes stay in memory."""
import unittest
from copy import deepcopy
from client import open_index
from commons_engine import Engine
from platform_adapter import Platform, match, paths, group


class Oracle(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = open_index()

    def test_aliases(self):
        for a, b, key in [("amd64", "x86_64", "p412a"), ("arm64", "aarch64", "p15c4")]:
            self.assertEqual(self.app.resolve(a, "Debian"), [key])
            self.assertEqual(self.app.resolve(b, "Alpine"), [key])
            self.assertEqual(self.app.resolve(a, "Alpine"), [])
        terms = [["debianName","eq","amd64"],["abi","eq","C"],["build","eq","7"],["rosetta","eq",True]]
        result = self.app.assess("p412a", [terms])["constraints"]
        self.assertEqual(result["verdict"], "unknown")
        self.assertEqual([t["actual"] for t in result["paths"][0]["constraints"]],
                         ["amd64", None, None, None])
        doc = deepcopy(self.app.doc)
        for r in doc["records"]:
            if r["id"] in ("p018f","pab32"):
                r["aliases"].append("Dawn")
        product = Platform(Engine(doc), doc, self.app.profiles)
        self.assertEqual(product.run("resolve", name="Dawn"),
                         dict(ids=["p018f","pab32"], resolution="ambiguous"))
        self.assertEqual(product.engine.run("find",query="Dawn")["value"], ["pab32","p018f"])

    def test_namespaces(self):
        # Isolate each catalog before lookup. No inference from a different catalog.
        for key, names in [("p412a",["amd64","x86_64"]), ("p15c4",["arm64","aarch64"])]:
            doc = deepcopy(self.app.doc)
            doc["records"] = [r for r in doc["records"] if r["id"]==key]
            doc["records"][0]["aliases"] = names
            app = Platform(Engine(doc),doc,self.app.profiles)
            for name in names:
                self.assertEqual(app.resolve(name),[key])
            if key=="p15c4":
                self.assertEqual(app.resolve("amd64"),[])
            else:
                terms = [["isa","eq","Q"],["abi","eq","C"],["build","eq","7"],["extension","eq","S"]]
                r = paths([terms],lambda k: ("Q" if k=="isa" else None,["A1"],"cpu","missing"))
                self.assertEqual([v["verdict"] for v in r["paths"][0]["constraints"]],
                                 ["satisfied","unknown","unknown","unknown"])
                self.assertEqual(r["verdict"],"unknown")

    def test_execution(self):
        native = dict(host="Q", kernel="K", process="Q", mode="native")
        trans = dict(host="Q", kernel="K", process="R", guest="R", enabled=True, mode="translated")
        def evaluate(row):
            return paths([[[k,"eq",v] for k,v in d.items()] for d in [native, trans]],
                         lambda k: (row.get(k), ["T2"], k, "missing"))
        reverse = evaluate(dict(trans,host="R",process="Q",guest="Q"))
        self.assertEqual({t["field"] for t in reverse["paths"][1]["constraints"]
                          if t["verdict"]=="contradicted"}, {"host","process","guest"})
        for key in ("guest","kernel","process","enabled",None):
            row = dict(trans,image="R")
            if key:
                del row[key]
            result = evaluate(row)
            expected = "unknown" if key else "satisfied"
            self.assertEqual([p["verdict"] for p in result["paths"]], ["contradicted",expected])
            self.assertEqual(result["verdict"],expected)

    def test_observation(self):
        doc = deepcopy(self.app.doc)
        key = "p7ec1"
        row = next(r for r in doc["records"] if r["id"]==key)
        row["facts"]["build"]["value"]="5"
        profiles = {"targets":{key:dict(scope="O1",inputs={"host.build":"string"},
                                        paths=[[["host.build","eq","build"]]])}}
        app = Platform(Engine(doc),doc,profiles)
        for build, status, observation in [("4","contradicted","succeeded"),("5","satisfied","untested")]:
            result = app.assess(key,[[["build","eq",build]]],{"host.build":build},observation)
            self.assertEqual(result["constraints"]["verdict"],status)
            self.assertEqual(result["support"]["verdict"],status)
            self.assertEqual(result["userObservation"],observation)
            self.assertEqual(result["deployment"],"unverified")

    def test_time(self):
        self.assertTrue(match("10","versionAtLeast","9"))
        self.assertFalse(match("9","versionAtLeast","10"))
        # A known prerelease exclusion is decisive even when generic order is unknown.
        with self.subTest(prompt=38):
            self.assertIs(group("all",[match("10-rc","ne","10-rc"), match("10-rc","versionAtLeast","9")]),False)
        for stored in ("10-rc","calendar-9"):
            with self.subTest(stored=stored):
                self.assertIsNone(match(stored,"versionAtLeast","9"))
        with self.assertRaises(ValueError):
            match("9","versionAtLeast","10-rc")

    def test_historical(self):
        self.assertEqual(self.app.engine.run("successor",id="pab32")["value"][0]["link"]["id"],"p018f")
        self.assertTrue(self.app.lifecycle("p018f",20270101)["value"])
        self.assertIs(self.app.lifecycle("pab32",20270101)["value"],False)
        for day, expected in [(20260711,True),(20260712,False)]:
            self.assertIs(self.app.lifecycle("pab32",day)["value"],expected)
        for day, expected in [(20260610,"contradicted"),(20260611,"unknown"),
                              (20260711,"unknown"),(20260712,"satisfied"),
                              (20270101,"satisfied"),(20280630,"satisfied"),
                              (20280701,"contradicted")]:
            with self.subTest(day=day):
                self.assertEqual(self.app.lifecycle("pab32",day,"LTS","amd64")["verdict"],expected)
        self.assertEqual(self.app.lifecycle("p018f",20290101,"LTS","amd64")["verdict"],"unknown")

    def test_rule_withdrawal(self):
        doc = deepcopy(self.app.doc)
        self.assertTrue(self.app.engine.run("available",id="p018f",day=20270101)["value"])
        for ref in doc["rules"]["operations"]["available"]["evidence"]:
            doc["evidence"][ref]["status"]="withdrawn"
        r = Engine(doc).run("available",id="p018f",day=20270101)
        self.assertEqual(r["status"], "unresolved")
        self.assertIsNone(r["value"])


if __name__=="__main__":
    unittest.main()
