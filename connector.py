PLAN = {
  "base_url": "https://api.calendly.com",
  "auth": "bearer",
  "endpoints": [
    {
      "path": "/users/me",
      "method": "GET",
      "scope": "users:read",
      "fields": {
        "name": "resource.name",
        "organization": "resource.current_organization"
      },
      "pagination": "none",
      "source": "https://developer.calendly.com/api-docs/calendly-api/users/get-current-user"
    },
    {
      "path": "/organization_memberships",
      "method": "GET",
      "scope": "organizations:read",
      "fields": {
        "id": "user.uri",
        "name": "user.name",
        "email": "user.email",
        "role": "role",
        "joined": "created_at"
      },
      "pagination": "page_token -> pagination.next_page_token",
      "source": "https://developer.calendly.com/api-docs/calendly-api/organizations/list-organization-memberships"
    },
    {
      "path": "/scheduled_events",
      "method": "GET",
      "scope": "scheduled_events:read",
      "fields": {
        "hosts": "event_memberships[].user",
        "start": "start_time",
        "status": "status"
      },
      "pagination": "page_token -> pagination.next_page_token",
      "source": "https://developer.calendly.com/api-docs/calendly-api/scheduled-events/list-scheduled-events"
    }
  ]
}
import os, json, time, logging, re
from datetime import datetime, timezone, timedelta
from urllib.request import Request, build_opener, HTTPRedirectHandler
from urllib.error import HTTPError
from urllib.parse import urlencode


class StopRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


def live(path, query, token):
    request = Request(
        PLAN["base_url"] + path + ("?" + urlencode(query) if query else ""),
        headers={
            "Authorization": "Bearer " + token,
            "User-Agent": "ConnectorStudio/1.0 (Calendly read-only integration; Python)",
            "Accept": "application/json",
        },
    )
    try:
        with build_opener(StopRedirect).open(request, timeout=12) as response:
            return response.status, response.headers, json.loads(response.read(4000000))
    except HTTPError as e:
        return e.code, e.headers, None


def lookup(row, path):
    for key in path.split("."):
        row = row[key]
    return row


def run(token, transport=live, sleep=time.sleep, now=None, log=logging.info):
    if not token:
        raise ValueError("Token required")
    now = now or datetime.now(timezone.utc)
    start = now - timedelta(days=60)
    me, members, events = PLAN["endpoints"]

    def get(op, q):
        for attempt in range(3):
            status, h, data = transport(op["path"], q, token)
            log(
                json.dumps(
                    dict(path=op["path"], status=status, attempt=attempt + 1)
                ).replace(token, "[REDACTED]")
            )
            if status == 200 and isinstance(data, dict):
                return data
            if status == 401:
                raise PermissionError("Replace the token.")
            if status == 403:
                raise PermissionError("Check organization privileges.")
            if status not in (429, 500, 502, 503, 504) or attempt == 2:
                raise ValueError("Incomplete sync")
            wait = int(h.get("X-RateLimit-Reset", 60)) if status == 429 else 2**attempt
            if not 0 <= wait <= 60:
                raise ValueError("Retry deferred")
            sleep(wait)

    profile = get(me, {})
    org = lookup(profile, me["fields"]["organization"])
    if not isinstance(org, str) or not org.startswith(
        PLAN["base_url"] + "/organizations/"
    ):
        raise ValueError("Unknown organization")

    def pages(op, **filters):
        q = dict(organization=org, count=20, **filters)
        seen = set()
        for _ in range(100):
            result = get(op, q)
            if not isinstance(result.get("collection"), list):
                raise ValueError("Malformed response")
            yield from result["collection"]
            cursor = result["pagination"]["next_page_token"]
            if cursor is None:
                return
            if not isinstance(cursor, str) or not cursor or cursor in seen:
                raise ValueError("Invalid page token")
            seen.add(cursor)
            q["page_token"] = cursor
        raise ValueError("Page limit exceeded")

    def valid_user(value):
        return isinstance(value, str) and re.fullmatch(
            re.escape(PLAN["base_url"]) + r"/users/[A-Za-z0-9_-]+", value
        )

    people = {}
    for row in pages(members):
        item = {k: lookup(row, v) for k, v in members["fields"].items()}
        if not valid_user(item["id"]) or item["id"] in people:
            raise ValueError("Ambiguous membership")
        people[item["id"]] = item
    if not people:
        raise ValueError("Missing organization roster")
    hosts = set()
    for row in pages(
        events,
        status="active",
        min_start_time=start.isoformat(),
        max_start_time=now.isoformat(),
    ):
        if row.get("status") not in ("active", "canceled"):
            raise ValueError("Unknown event status")
        if (
            row["status"] == "canceled"
            or not start <= datetime.fromisoformat(row["start_time"]) < now
        ):
            continue
        if not row.get("event_memberships"):
            raise ValueError("Host missing")
        for host in row["event_memberships"]:
            if not isinstance(host, dict) or not valid_user(host.get("user")):
                raise ValueError("Host missing")
            hosts.add(host["user"])
    for uid, item in people.items():
        joined = datetime.fromisoformat(item["joined"])
        item["result"] = (
            "Recent" if joined > start else "Activity" if uid in hosts else "Review"
        )
    return list(people.values())


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    rows = run(os.environ.get("CALENDLY_TOKEN"))
    print(
        json.dumps(
            {
                k: sum(x["result"] == k for x in rows)
                for k in ("Activity", "Recent", "Review")
            }
        )
    )
