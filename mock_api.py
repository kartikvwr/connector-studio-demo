from datetime import datetime, timedelta, timezone

NOW = datetime(2026, 12, 25, tzinfo=timezone.utc)
BASE = "https://api.calendly.com"


def date(d):
    return (NOW - timedelta(days=d)).isoformat()


def uid(i):
    return f"{BASE}/users/{i}"


class Mock:
    def __init__(self, mode="normal"):
        self.mode = mode
        self.calls = []
        self.people = [
            dict(
                user=dict(uri=uid(i), name=f"Member {i:02}", email=f"m{i}@example.org"),
                role="user",
                created_at=date(8 if i > 47 else 90),
            )
            for i in range(1, 51)
        ]
        self.events = [
            dict(
                status="active",
                start_time=date(i),
                event_memberships=[dict(user=uid(1 + (i - 1) % 35))],
            )
            for i in range(1, 61)
        ]

    def __call__(self, path, q, token):
        self.calls.append((path, q.copy()))
        if self.mode in ("401", "403", "500", "limit"):
            return (429 if self.mode == "limit" else int(self.mode)), {}, None
        if self.mode == "429" and len(self.calls) == 1:
            return 429, {"X-RateLimit-Reset": "2"}, None
        if path == "/users/me":
            return (
                200,
                {},
                dict(
                    resource=dict(
                        name="Member 01",
                        current_organization=BASE + "/organizations/demo",
                    )
                ),
            )
        data = {
            "/organization_memberships": self.people,
            "/scheduled_events": self.events,
        }[path]
        n = int(q.get("page_token", 0))
        if self.mode == "bad" and data is self.events and n == 20:
            return 200, {}, dict(collection=None)
        return (
            200,
            {},
            dict(
                collection=data[n : n + 20],
                pagination=dict(
                    next_page_token="20"
                    if self.mode == "loop"
                    else str(n + 20)
                    if n + 20 < len(data)
                    else None
                ),
            ),
        )
