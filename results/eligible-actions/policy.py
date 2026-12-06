def eligible(rule):
    kind, first, extra, limit = rule
    if any(value is None for value in (first, extra, limit)):
        return False
    if kind == "arrival":
        return first + extra < limit
    if kind == "budget":
        return first + extra <= limit
    raise ValueError(f"Unknown rule: {kind}")


def options(rules):
    return [code for code, rule in zip("AB", rules, strict=True) if eligible(rule)] + ["Q"]
