"""Verify: first gate of the sale-probe verifier, wired by import.

Calls `sourcify()` from ~/workspace/tools/sale-probe/sale_probe.py (imported,
not modified; sale-probe's own cache writes are its normal runtime behavior).
That gives the Sourcify match level + deployment (deployer) for a contract —
gate (a) of the Sentinel doctrine: an unverified contract is rejected before
any further probing.

Verdict mapping (v0, gate (a) only). Sourcify v2's `match` field as observed
live 2026-12-03: "match" for a fully verified contract (the Uniswap V3
factory on Base), "partial_match" for partial, null for none. sale_probe
itself only gates on truthiness of this field; we keep the finer split:
  "match" / "exact_match" -> GOOD      (source fully verified)
  "partial_match"         -> POTENSIAL (source partially verified)
  falsy                   -> BAD       (unverified contract; gate (a) failed)

The full sale-probe battery (ABI view reads via batch-read) is NOT wired in
v0; it runs as the sale_probe.py CLI. Wiring it is the next build step.

Returns: {contract, chain, chain_id, sourcify_match, deployer, verdict,
          reasons}
"""

import os
import sys

SALE_PROBE_DIR = os.path.expanduser("~/workspace/tools/sale-probe")
if SALE_PROBE_DIR not in sys.path:
    sys.path.insert(0, SALE_PROBE_DIR)

CHAIN_IDS = {"bsc": "56", "base": "8453", "eth": "1", "ethereum": "1"}


def verify(contract: str, chain: str = "bsc") -> dict:
    chain_id = CHAIN_IDS.get(chain.lower())
    if chain_id is None:
        raise ValueError(f"unknown chain name: {chain!r} "
                         f"(known: {sorted(CHAIN_IDS)})")
    import sale_probe  # imported lazily so module import never fails hard
    s = sale_probe.sourcify(chain_id, contract)
    match = s.get("match")
    dep = s.get("deployment") or {}
    deployer = dep.get("deployer")
    if match in ("exact_match", "match"):
        verdict = "GOOD"
        reasons = [f"sourcify {match}: source fully verified"]
    elif match == "partial_match":
        verdict = "POTENSIAL"
        reasons = ["sourcify partial_match: deeper probe required"]
    else:
        verdict = "BAD"
        reasons = ["no sourcify match: contract unverified, gate (a) failed"]
    if deployer:
        reasons.append(f"deployer: {deployer}")
    return {
        "contract": contract,
        "chain": chain,
        "chain_id": chain_id,
        "sourcify_match": match,
        "deployer": deployer,
        "verdict": verdict,
        "reasons": reasons,
    }
