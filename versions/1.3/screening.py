"""Local ordering of interval checks. The input must contain no outcomes."""
VERSION = "1.3"
LIMIT = 4096


def validate(start, end, checks, budget, renewal):
    if any(type(x) is not int for x in (start, end, budget)):
        raise ValueError("Integer bounds and budget required")
    if not -(2**52) < start < end < 2**52 or not 1 <= budget <= LIMIT:
        raise ValueError("Out of range")
    if type(renewal) is not bool or not isinstance(checks, list) or not 1 <= len(checks) <= LIMIT:
        raise ValueError("Invalid candidate list")
    if any(type(x) is not int or not start-1 <= x <= end+1 for x in checks):
        raise ValueError("Check outside interval and its one-tick margin")
    if len(set(checks)) != len(checks):
        raise ValueError("Duplicate coordinate")


def prioritize(start, end, checks):
    anchors = (start, end, start-1, end-1, end+1, start+1)
    available = set(checks)
    return [v for v in dict.fromkeys(anchors) if v in available] + [v for v in checks if v not in anchors]


def plan(start, end, checks, budget=5, renewal=False):
    """Checks are unique integer coordinates in descending upstream priority."""
    validate(start, end, checks, budget, renewal)
    ordered = prioritize(start, end, checks)
    # Reserve distinct slots for both outcomes of a changed renewal rule.
    if renewal:
        ordered[1:1] = ["active", "cancelled"]
    return dict(version=VERSION, probes=ordered[:budget], candidates=len(ordered))


if __name__ == "__main__":
    import json, sys
    print(json.dumps(plan(**json.load(sys.stdin))))
