"""Sentinel entrypoint: discover -> verify -> guard, read-only by default."""

from . import discovery, guard, verify


def run(limit: int = 20) -> list[dict]:
    results = []
    for cand in discovery.discover(limit=limit):
        verdict = verify.verify(cand["contract"], chain=cand.get("chain", "bsc"))
        ok, reason = guard.allowed({**cand, **verdict})
        results.append({**cand, "verdict": verdict, "action_allowed": ok, "reason": reason})
    return results


if __name__ == "__main__":
    for row in run():
        print(row)
