import json
from pathlib import Path

from spec import REFERENCE
from validator import validate


def generate(plan, doc=None):
    approved = validate(plan, doc)
    return (
        "PLAN = "
        + json.dumps(approved, indent=2)
        + "\n"
        + Path(__file__).with_name("runtime.py").read_text()
    )


if __name__ == "__main__":
    print(generate(REFERENCE))
