import copy
import unittest
from collections import Counter

import connector
from generator import REFERENCE, generate
from mock_api import NOW, Mock, date, uid


class Suite(unittest.TestCase):
    def sync(self, mode="normal", mock=None):
        self.m = mock or Mock(mode)
        self.logs = []
        self.wait = []
        return connector.run(
            "fake-secret", self.m, self.wait.append, NOW, self.logs.append
        )

    def test_generated_source(self):
        from pathlib import Path

        self.assertEqual(
            generate(REFERENCE).strip(), Path("connector.py").read_text().strip()
        )

    def test_identified_api_client(self):
        from unittest.mock import patch

        with patch.object(connector, "build_opener") as opener:
            client = opener.return_value
            response = client.open.return_value.__enter__.return_value
            response.status = 200
            response.read.return_value = b'{}'
            connector.live("/users/me", {}, "placeholder")
            request = client.open.call_args.args[0]
            self.assertEqual(request.full_url, "https://api.calendly.com/users/me")
            self.assertEqual(request.get_method(), "GET")
            self.assertTrue(request.get_header("User-agent").startswith("ConnectorStudio/"))
            self.assertEqual(request.get_header("Accept"), "application/json")
            self.assertEqual(request.get_header("Authorization"), "Bearer placeholder")

    def test_401(self):
        with self.assertRaises(PermissionError):
            self.sync("401")
        self.assertEqual(len(self.logs), 1)

    def test_403(self):
        with self.assertRaises(PermissionError):
            self.sync("403")

    def test_429(self):
        self.sync("429")
        self.assertEqual(self.wait, [2])

    def test_retry_cap(self):
        for m in ("limit", "500"):
            with self.assertRaises(ValueError):
                self.sync(m)
            self.assertEqual(len(self.logs), 3)

    def test_pagination_and_counts(self):
        self.assertEqual(
            Counter(r["result"] for r in self.sync()),
            dict(Activity=35, Recent=3, Review=12),
        )
        self.assertEqual(len(self.logs), 7)

    def test_partial_response(self):
        with self.assertRaises(ValueError):
            self.sync("bad")

    def test_loop(self):
        with self.assertRaises(ValueError):
            self.sync("loop")

    def test_logs(self):
        self.sync()
        for s in ["fake-secret", "@example.org", "Member 01", "Bearer"]:
            self.assertNotIn(s, str(self.logs))

    def test_endpoint(self):
        for field, value in [
            ("path", "/invented"),
            ("method", "DELETE"),
            ("scope", "users:write"),
        ]:
            p = copy.deepcopy(REFERENCE)
            p["endpoints"][0][field] = value
            with self.assertRaises(ValueError):
                generate(p)

    def test_domain(self):
        with self.assertRaises(ValueError):
            generate(dict(REFERENCE, base_url="https://example.org"))

    def test_cohost(self):
        m = Mock()
        m.events[0]["event_memberships"].append(dict(user=uid(36)))
        self.assertEqual(self.sync(mock=m)[35]["result"], "Activity")

    def test_cancelled_future(self):
        m = Mock()
        for status, days in [("canceled", 1), ("active", -3)]:
            m.events.append(
                dict(
                    status=status,
                    start_time=date(days),
                    event_memberships=[dict(user=uid(36))],
                )
            )
        self.assertEqual(self.sync(mock=m)[35]["result"], "Review")

    def test_redaction(self):
        logs = []
        connector.run("users", Mock(), lambda x: None, NOW, logs.append)
        self.assertIn("[REDACTED]", logs[0])
        self.assertNotIn("users", logs[0])
