"""Local-only Calendly preflight. Credentials remain in memory."""

import getpass
import json
import os
import sys
from urllib.error import HTTPError, URLError
from urllib.request import HTTPRedirectHandler, Request, build_opener


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


def check(token, client=None):
    if not token or any(c.isspace() for c in token):
        return False, "Missing or invalid token."
    try:
        req = Request(
            "https://api.calendly.com/users/me",
            headers={
                    "Authorization": "Bearer " + token,
                    "User-Agent": "ConnectorStudio/1.0 (Calendly read-only integration; Python)",
                    "Accept": "application/json",
                },
        )
        with (client or build_opener(NoRedirect)).open(req, timeout=12) as response:
            data = json.loads(response.read(512000))
            name = data["resource"]["name"]
            if response.status == 200 and isinstance(name, str) and name.strip():
                return True, "Connected as " + name.replace(token, "[REDACTED]")
    except HTTPError as exc:
        return False, {
            401: "Token rejected. Check or replace it.",
            403: "Access denied. Check users:read.",
            429: "Rate limited. Try later.",
        }.get(exc.code, f"HTTP {exc.code}.")
    except (URLError, OSError):
        return False, "Network unavailable. Check connectivity and try again."
    except (ValueError, KeyError, TypeError):
        pass
    return False, "Unexpected Calendly response."


if __name__ == "__main__":
    secret = os.getenv("CALENDLY_TOKEN")
    if not secret and sys.stdin.isatty():
        secret = getpass.getpass("Calendly token (hidden, never saved): ").strip()
    ok, message = check(secret)
    print(message)
    sys.exit(0 if ok else 1)
