import json
import tempfile
import unittest
from pathlib import Path

from lead_store import save_lead
from siteops import generate, qa, validate


ROOT = Path(__file__).parents[1]
EXAMPLE = ROOT / "examples" / "entropy-studios"


class SiteOpsTests(unittest.TestCase):
    def test_example_spec_is_valid(self):
        spec = json.loads((EXAMPLE / "project-spec.json").read_text())
        facts = json.loads((EXAMPLE / "facts.json").read_text())
        self.assertEqual([], validate(spec, facts))

    def test_unsupported_fact_is_blocked(self):
        spec = json.loads((EXAMPLE / "project-spec.json").read_text())
        facts = json.loads((EXAMPLE / "facts.json").read_text())
        spec["pages"][0]["fact_keys"].append("invented_award")
        self.assertTrue(any("Unsupported fact key" in error for error in validate(spec, facts)))

    def test_generation_and_qa(self):
        with tempfile.TemporaryDirectory() as tmp:
            dist = Path(tmp) / "dist"
            plan = generate(EXAMPLE, dist)
            report = qa(dist)
            self.assertEqual(5, plan["page_count"])
            self.assertTrue(report["passed"], report)
            self.assertTrue((dist / "contact" / "index.html").exists())

    def test_lead_is_idempotent(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "leads.jsonl"
            payload = {"idempotency_key":"abc","name":"Sidd","email":"s@example.com","service":"Event photography","details":"Demo"}
            _, first = save_lead(path, payload)
            _, second = save_lead(path, payload)
            self.assertTrue(first)
            self.assertFalse(second)
            self.assertEqual(1, len(path.read_text().splitlines()))

    def test_lead_requires_idempotency_key(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(ValueError):
                save_lead(Path(tmp) / "leads.jsonl", {"email":"s@example.com"})


if __name__ == "__main__":
    unittest.main()

