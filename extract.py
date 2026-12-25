"""Project the public API into operation and field names, never credentials or records."""

import hashlib
import json
import re
from pathlib import Path

from spec import BASE

VENDOR = "https://developer.calendly.com/openapi/calendly-api.yaml"


def project(doc):
    if not str(doc.get("openapi", "")).startswith("3.") or [
        s["url"].rstrip("/") for s in doc["servers"]
    ] != [BASE]:
        raise ValueError("Expected one Calendly server and an OpenAPI 3 document")

    def walk(node, prefix="", refs=()):
        if len(refs) > 14 or len(prefix) > 200:
            raise ValueError("Schema nesting limit")
        if "$ref" in node:
            key = node["$ref"]
            if not key.startswith("#/components/schemas/"):
                raise ValueError("Only local schemas are permitted")
            if key in refs:
                return
            yield from walk(
                doc["components"]["schemas"][key.split("/")[-1]], prefix, refs + (key,)
            )
        elif "properties" in node:
            for k, v in node["properties"].items():
                yield from walk(v, (prefix + "." if prefix else "") + k, refs)
        elif "items" in node:
            yield from walk(node["items"], prefix + "[]", refs)
        elif "allOf" in node:
            for section in node["allOf"]:
                yield from walk(section, prefix, refs)
        elif prefix:
            yield prefix

    routes = []
    for path, item in doc["paths"].items():
        if "get" not in item or "{" in path:
            continue
        op = item["get"]
        if "servers" in op or "servers" in item:
            raise ValueError("Server override")
        resp = (
            op.get("responses", {})
            .get("200", {})
            .get("content", {})
            .get("application/json", {})
            .get("schema")
        )
        if not resp:
            continue
        scopes = sorted(set(re.findall(r"([a-z_]+:read)\b", op.get("description", ""))))
        security = op.get("security", doc.get("security", []))
        kinds = {
            doc["components"]["securitySchemes"][k].get("scheme", "unknown")
            for scheme in security
            for k in scheme
        }
        routes.append(
            dict(
                path=path,
                method="GET",
                title=op.get("summary", "")[:100],
                auth="bearer" if kinds == {"bearer"} else "unknown",
                scopes=scopes,
                params=[p.get("name") for p in op.get("parameters", [])],
                fields=sorted(set(walk(resp))),
            )
        )
    return routes


def main():
    import sys

    import yaml

    raw = Path(sys.argv[1]).read_bytes()
    doc = yaml.safe_load(raw)
    routes = project(doc)
    meta = {
        "source": VENDOR,
        "sha256": hashlib.sha256(raw).hexdigest(),
        "paths": len(doc["paths"]),
        "operations": routes,
    }
    Path("evidence/catalog.json").write_text(json.dumps(meta, indent=2))
    print(meta["paths"], "paths,", len(routes), "candidate reads")


if __name__ == "__main__":
    main()
