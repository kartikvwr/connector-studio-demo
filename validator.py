from spec import REFERENCE, Plan, reduce_doc


def validate(plan, doc=None):
    obj = Plan.model_validate(plan).model_dump()
    if any(e["method"] != "GET" for e in obj["endpoints"]):
        raise ValueError(
            "This connector could remove users. Only read access is allowed."
        )
    if doc is not None:
        reduce_doc(doc)
    if obj != REFERENCE:
        raise ValueError(
            "Unreviewed domain, scope, path, mapping or pagination. Approval blocked."
        )
    return obj
