from pathlib import PurePosixPath


def reconcile(base, planned, observed):
    """Classify three inventories by path and catch structural clashes in the candidate tree."""
    rows = []
    chosen = set()
    counts = dict.fromkeys(("unchanged", "planned", "local", "converged", "conflict"), 0)
    for path in sorted(base.keys() | planned.keys() | observed.keys()):
        old, intended, actual = base.get(path), planned.get(path), observed.get(path)
        if old == intended == actual:
            status = "unchanged"
        elif intended == actual:
            status = "converged"
        elif intended == old:
            status = "local"
        elif actual == old:
            status = "planned"
        else:
            status = "conflict"
        counts[status] += 1
        if status != "unchanged":
            rows.append(dict(path=path, status=status, base=old, planned=intended, observed=actual))
        if status != "conflict":
            merged = actual if status == "local" else intended
            if merged is not None:
                chosen.add(path)
    collisions = []
    for name in sorted(chosen):
        for parent in PurePosixPath(name).parents:
            if str(parent) in chosen:
                collisions.append({"ancestor": str(parent), "descendant": name})
    return {"counts": counts, "paths": rows, "structural_conflicts": collisions,
            "needs_review": bool(counts["conflict"] or collisions)}
