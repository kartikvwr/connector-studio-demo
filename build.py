"""Rebuild the static replay from the local extraction evidence."""

import json
from pathlib import Path

from benchmark import MODELS, evaluate
from generator import generate
from mock_api import Mock


def load():
    catalog = json.loads(Path("evidence/catalog.json").read_text())["operations"]
    trials = []
    for model in [MODELS[1], MODELS[0], MODELS[2]]:
        file = Path("evidence") / model.replace(":", "-")
        observed = json.loads(Path(str(file) + ".json").read_text())
        checked, plan = evaluate(observed, catalog)
        if checked != observed:
            raise ValueError("Evidence does not match current policy")
        if checked["approved"]:
            code = generate(plan)
            Path(str(file) + ".py").write_text(code)
        trials.append(dict(checked, plan=plan))
    if not trials[0]["approved"]:
        raise ValueError("Default plan blocked")
    m = Mock()
    code = generate(trials[0]["plan"])
    Path("connector.py").write_text(code)
    return dict(
        plan=trials[0]["plan"],
        people=m.people,
        events=m.events,
        code=code,
        trials=trials,
    )


if __name__ == "__main__":
    data = load()
    encoded = json.dumps(data, separators=(",", ":")).replace("<", r"\u003c")
    Path("index.html").write_text(
        Path("template.html").read_text().replace("/*DATA*/", encoded)
    )
