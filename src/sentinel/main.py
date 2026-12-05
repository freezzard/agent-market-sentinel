"""Sentinel entrypoint: discover -> verify -> guard, read-only by default.

Demo flow (what `python -m sentinel.main` prints):
  1. Discover live candidate pools (Uniswap API anchor + on-chain Base V3
     PoolCreated logs + GeckoTerminal new pools on Uniswap DEXes).
  2. Verify the first `verify_top` pool tokens with the full sale-probe
     battery (Sourcify gate + ABI view reads + owner-power scan).
  3. Run every verdict through the guard: nothing discovered live is
     pre-cleared, so every action comes back blocked with its reason.
  4. Sanity-check the verifier itself against a known-good contract
     (the Uniswap V3 factory on Base), which must come back GOOD.
"""

import json

from . import discovery, guard, verify

# Uniswap V3 factory on Base — the known-good control for the demo.
CONTROL = ("0x33128a8fC17869897dcE68Ed026d694621f6FDfD", "base")


def run(limit: int = 20, verify_top: int = 5) -> list[dict]:
    results = []
    verified = 0
    for cand in discovery.discover(limit=limit):
        if cand.get("pool") is None:
            # Price anchor from the official API: not a mint candidate.
            results.append({**cand, "verdict": {"status": "ANCHOR"},
                            "action_allowed": False,
                            "reason": "price anchor only"})
            continue
        if verified >= verify_top:
            results.append({**cand, "verdict": {"status": "DISCOVERED"},
                            "action_allowed": False,
                            "reason": "not in verify_top for this run"})
            continue
        verified += 1
        verdict = verify.verify(cand["base_token"],
                                chain=cand.get("chain", "bsc"))
        ok, reason = guard.allowed({**cand, **verdict})
        results.append({**cand, "verdict": verdict,
                        "action_allowed": ok, "reason": reason})
    return results


def _fmt_row(row: dict) -> str:
    v = row.get("verdict") or {}
    status = v.get("verdict") or v.get("status") or "?"
    price = row.get("price_usd")
    price_s = f"${price:.8f}" if isinstance(price, float) else "n/a"
    lines = [f"- pool {row.get('pool')} ({row.get('dex')} on "
             f"{row.get('chain')})",
             f"  token {row.get('base_token')}  price {price_s}  "
             f"verdict {status}  action_allowed={row['action_allowed']} "
             f"({row['reason']})"]
    for r in v.get("reasons", []):
        lines.append(f"    · {r}")
    return "\n".join(lines)


if __name__ == "__main__":
    rows = run()
    print("=== Agent Market Sentinel — live demo run ===")
    for row in rows:
        print(_fmt_row(row))
    addr, chain = CONTROL
    print(f"\n=== Control check: Uniswap V3 factory on Base ({addr}) ===")
    v = verify.verify(addr, chain=chain)
    print(json.dumps({k: v[k] for k in ("verdict", "sourcify_match",
                                        "deployer", "family", "flags")},
                     indent=2))
    for r in v["reasons"]:
        print(f"  · {r}")
