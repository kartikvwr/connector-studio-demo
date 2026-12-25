"""Exercise real model outputs on a synthetic workspace without needing a network."""

import copy
import json
import runpy
import unittest
from collections import Counter
from pathlib import Path

from benchmark import evaluate
from extract import project
from generator import generate
from mock_api import NOW, Mock
from spec import REFERENCE


def read(name):
    return json.loads(Path("evidence/" + name + ".json").read_text())


class Evidence(unittest.TestCase):
    def setUp(self):
        self.ops = read("catalog")["operations"]

    def test_failed_model_cannot_generate(self):
        trial, plan = evaluate(read("qwen3.5-2b"), self.ops)
        self.assertFalse(trial["approved"])
        self.assertEqual(trial["fields_correct"], 2)
        with self.assertRaises(ValueError):
            generate(plan)

    def test_accepted_files_execute_end_to_end(self):
        for name in ("qwen3.5-4b", "gemma3-12b"):
            with self.subTest(model=name):
                raw = read(name)
                trial, plan = evaluate(raw, self.ops)
                self.assertEqual(raw, trial)
                self.assertTrue(trial["approved"])
                self.assertEqual(plan, REFERENCE)
                file = Path("evidence/" + name + ".py")
                self.assertEqual(generate(plan), file.read_text())
                api = Mock()
                rows = runpy.run_path(str(file))["run"]("test-only", api, now=NOW)
                self.assertEqual(len(api.calls), 7)
                self.assertEqual(
                    Counter(r["result"] for r in rows),
                    dict(Activity=35, Review=12, Recent=3),
                )
                self.assertEqual(
                    [x["name"] for x in rows if x["result"] == "Review"],
                    [f"Member {i}" for i in range(36, 48)],
                )

    def test_document_drift(self):
        for field in ("fields", "auth", "params", "scopes", "method"):
            ops = copy.deepcopy(self.ops)
            next(x for x in ops if x["path"] == "/scheduled_events")[field] = (
                [] if field not in ("method", "auth") else "unknown"
            )
            self.assertFalse(evaluate(read("qwen3.5-4b"), ops)[0]["approved"])

    def test_malformed_host_blocks_review(self):
        from connector import run

        for invalid in (
            "",
            "other-host",
            "https://api.calendly.com/users/",
            "https://elsewhere.example/users/3",
            None,
        ):
            api = Mock()
            api.events[-1]["event_memberships"] = [{"user": invalid}]
            with self.assertRaises(ValueError):
                run("test", api, now=NOW)

    def test_empty_roster_or_unknown_status(self):
        from connector import run

        for case in ("empty", "bad"):
            api = Mock()
            if case == "empty":
                api.people = []
            else:
                api.events[0]["status"] = "unknown"
            with self.assertRaises(ValueError):
                run("test", api, now=NOW)

    def test_server_override_or_external_reference(self):
        data = json.loads(Path("example.json").read_text())
        op = data["paths"]["/users/me"]["get"]
        op["servers"] = []
        with self.assertRaises(ValueError):
            project(data)
        del op["servers"]
        op["responses"]["200"]["content"] = {
            "application/json": {"schema": {"$ref": "https://example.org/remote"}}
        }
        with self.assertRaises(ValueError):
            project(data)

    def test_openapi_sample_matches_recorded_plan(self):
        ops = project(json.loads(Path("example.json").read_text()))
        self.assertTrue(evaluate(read("qwen3.5-4b"), ops)[0]["approved"])
