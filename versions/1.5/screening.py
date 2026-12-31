"""Local ordering of interval checks. The input must contain no outcomes."""
VERSION = "1.5"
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


def expand(start, end, ordered, limit):
    """Split the widest untested gap. Equal gaps prefer smaller coordinates."""
    import heapq
    prefix = ordered[:5]
    points = sorted(set(prefix + [start-2, end+2]))
    gaps = []
    def add(left, right):
        if right-left > 1:
            heapq.heappush(gaps, (left-right, left, right))
    for left, right in zip(points, points[1:]):
        add(left, right)
    while gaps and len(prefix) < limit:
        _, left, right = heapq.heappop(gaps)
        mid = (left+right)//2
        prefix.append(mid)
        add(left, mid)
        add(mid, right)
    return list(dict.fromkeys(prefix + ordered))


def plan(start, end, checks, budget=5, renewal=False, margin=1, event=None):
    """Checks are unique integer coordinates in descending upstream priority."""
    validate(start, end, checks, budget, renewal)
    if type(margin) is not int or not 1 <= margin <= 4096:
        raise ValueError("Invalid margin")
    ordered = prioritize(start, end, checks)
    if event is not None:
        if type(event) is not int or not start < event < end:
            raise ValueError("Event must be an interior integer")
        # A supplied policy change is another boundary, independent of fault labels.
        ordered = list(dict.fromkeys([start, end, event] + ordered))
    ordered = expand(start, end, ordered, min(max(64, budget), end-start+3))
    # Reserve distinct slots for both outcomes of a changed renewal rule.
    if renewal:
        ordered[1:1] = ["active", "cancelled"]
    # Keep the inner review stable. Visit the outer halo in increasing distance.
    for distance in range(2, margin+1):
        if len(ordered) >= budget:
            break
        ordered.extend([start-distance, end+distance])
    probes = ordered[:budget]
    total = end-start+1+2*margin+2*renewal
    return dict(version=VERSION, probes=probes, candidates=len(ordered),
                domain_size=total, remaining=total-len(probes),
                exhaustive_plan=len(probes)==total)


def evaluate(test, **kwargs):
    """Local only. test returns True on success, False on failure, None if unknown."""
    result = plan(**kwargs)
    failures, unknown = [], []
    for probe in result['probes']:
        status = test(probe)
        if status is False:
            failures.append(probe)
        elif status is not True:
            unknown.append(probe)
    result.update(failures=failures, unknown=unknown,
                  verdict='failed' if failures else
                  'incomplete' if unknown or result['remaining'] else 'passed')
    return result


if __name__ == "__main__":
    import json, sys
    print(json.dumps(plan(**json.load(sys.stdin))))
