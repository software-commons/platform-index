import json
import subprocess
import unittest
from pathlib import Path


class Governance(unittest.TestCase):
    def test_contract(self):
        policy = "ab26f278422772f2d9e5d4dd016407d14372a710"
        digest = "14da3f31f697ab828d4a4560f060dbe511861020db54bea7bc531e20ea0855ce"
        adoption = json.loads(Path("sces/adoption.json").read_bytes())
        self.assertEqual(adoption["repository"], "software-commons/platform-index")
        self.assertEqual(adoption["policy_sha256"], digest)
        self.assertEqual(set(adoption["predicates"]), {
            "identity", "instruction-set", "binary-interface", "execution-layer",
            "target-support", "lifecycle",
        })
        for predicate in adoption["predicates"].values():
            self.assertTrue(predicate["targeted_review"])
            self.assertLessEqual({"edition", "publisher"}, set(predicate["scope_dimensions"]))
        instructions = Path("AGENTS.md").read_text(encoding="utf8")
        for pin in (policy, digest, "2db0a594e7dbc50c62659c9e306e9c2e3c48a0da"):
            self.assertIn(pin, instructions)
        caller = Path(".github/workflows/sces-ci.yml").read_text()
        self.assertIn("sces-validate.yml@" + policy, caller)
        self.assertIn("policy-ref: " + policy, caller)
        attr = subprocess.check_output(["git", "check-attr", "text", "sces/adoption.json"])
        self.assertEqual(attr.strip(), b"sces/adoption.json: text: unset")
