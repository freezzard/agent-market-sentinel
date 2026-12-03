"""Sentinel entrypoint: discover -> verify -> guard, read-only by default."""

from . import discovery, guard, verify


def run(limit: int = 20) -> list[dict]:
    results = []
    for cand in discovery.discover(limit=limit):
        if cand.get("pool") is None:
            # Price anchor from the official API: not a mint candidate.
            results.append({**cand, "verdict": {"status": "ANCHOR"},
                            "action_allowed": False,
                            "reason": "price anchor only"})
            continue
        verdict = verify.verify(cand["base_token"],
                                chain=cand.get("chain", "bsc"))
        ok, reason = guard.allowed({**cand, **verdict})
        results.append({**cand, "verdict": verdict,
                        "action_allowed": ok, "reason": reason})
    return results


if __name__ == "__main__":
    for row in run():
        print(row)
