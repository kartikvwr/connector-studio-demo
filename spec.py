"""Reviewed reference mapping for a narrow read-only Calendly connector."""

from pydantic import BaseModel, ConfigDict


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)


class Operation(Strict):
    path: str
    method: str
    scope: str
    fields: dict[str, str]
    pagination: str
    source: str


class Plan(Strict):
    base_url: str
    auth: str
    endpoints: list[Operation]


BASE = "https://api.calendly.com"
DOC = "https://developer.calendly.com/api-docs/calendly-api/"


def op(path, scope, fields, ref):
    return dict(
        path=path,
        method="GET",
        scope=scope,
        fields=fields,
        pagination="none"
        if path == "/users/me"
        else "page_token -> pagination.next_page_token",
        source=DOC + ref,
    )


REFERENCE = dict(
    base_url=BASE,
    auth="bearer",
    endpoints=[
        op(
            "/users/me",
            "users:read",
            {"name": "resource.name", "organization": "resource.current_organization"},
            "users/get-current-user",
        ),
        op(
            "/organization_memberships",
            "organizations:read",
            {
                "id": "user.uri",
                "name": "user.name",
                "email": "user.email",
                "role": "role",
                "joined": "created_at",
            },
            "organizations/list-organization-memberships",
        ),
        op(
            "/scheduled_events",
            "scheduled_events:read",
            {
                "hosts": "event_memberships[].user",
                "start": "start_time",
                "status": "status",
            },
            "scheduled-events/list-scheduled-events",
        ),
    ],
)


def reduce_doc(doc):
    if not isinstance(doc, dict) or not str(doc.get("openapi", "")).startswith("3."):
        raise ValueError("Use OpenAPI 3.")
    if BASE not in [s.get("url", "").rstrip("/") for s in doc.get("servers", [])]:
        raise ValueError("Unrecognized API server.")
    selected = {}
    for op in REFERENCE["endpoints"]:
        path = op["path"]
        item = doc["paths"][path]
        if "servers" in item or "servers" in item["get"]:
            raise ValueError("Server override.")
        selected[path] = {k: item[k] for k in ("get", "parameters") if k in item}
    refs = {}

    def visit(x):
        if isinstance(x, list):
            for v in x:
                visit(v)
        if isinstance(x, dict):
            if "$ref" in x:
                r = x["$ref"]
                if not r.startswith("#/components/"):
                    raise ValueError("External reference blocked.")
                if r not in refs:
                    y = doc
                    for part in r[2:].split("/"):
                        y = y[part.replace("~1", "/").replace("~0", "~")]
                    refs[r] = y
                    visit(y)
            for v in x.values():
                visit(v)

    visit(selected)
    return dict(
        server=BASE,
        paths=selected,
        references=refs,
        security=doc.get("components", {}).get("securitySchemes", {}),
    )
