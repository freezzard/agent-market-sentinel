"""Verify: the author's sale-probe verifier, wired in full.

Two layers, both read-only:

1. Gate (a) — Sourcify. `sourcify()` from
   ~/workspace/tools/sale-probe/sale_probe.py (imported, not modified).
   An unverified contract is rejected before any further probing.
   Sourcify v2 `match` values as observed live 2026-12-03:
   "match" (full) / "partial_match" / null (none).

2. ABI battery — built from the contract's real ABI with sale-probe's
   `build_spec()` (every view/pure 0-arg call, plus 1-arg views whose
   argument can be guessed safely) and executed as JSON-RPC batches via
   ~/workspace/tools/batch-read/batch_read.py. On top of the raw reads,
   Sentinel scans the full ABI for owner powers that matter before
   trusting a sale contract (withdraw / blacklist / tax setters / pause /
   rescue-style functions) and reads back the live sale state the views
   expose (owner, paused, price/cost, minted vs cap).

Verdict mapping:
  no Sourcify match                       -> BAD (gate (a) failed)
  partial_match                           -> POTENSIAL (deeper probe needed)
  full match + battery flags              -> POTENSIAL (caution, see reasons)
  full match + battery clean              -> GOOD

Returns: {contract, chain, chain_id, sourcify_match, deployer,
          fingerprint, function_count, family, battery, flags,
          verdict, reasons}
"""

import json
import os
import subprocess
import sys
import tempfile

SALE_PROBE_DIR = os.path.expanduser("~/workspace/tools/sale-probe")
if SALE_PROBE_DIR not in sys.path:
    sys.path.insert(0, SALE_PROBE_DIR)

BATCH_READ = os.path.expanduser("~/workspace/tools/batch-read/batch_read.py")
# batch_read.py needs pycryptodome; its own venv provides it. Fall back to
# the interpreter running Sentinel when the venv is absent.
_VENV_PY = os.path.expanduser("~/workspace/tools/batch-read/venv/bin/python")
BATCH_PY = _VENV_PY if os.path.exists(_VENV_PY) else sys.executable

CHAIN_IDS = {"bsc": "56", "base": "8453", "eth": "1", "ethereum": "1"}
# batch-read chain key + optional single-RPC override (batch-read ships
# endpoint lists for bsc/eth only; Base goes through its public RPC).
BATCH_CHAIN = {
    "bsc": ("bsc", None),
    "base": ("base", "https://base-rpc.publicnode.com"),
    "eth": ("eth", None),
    "ethereum": ("eth", None),
}

# Owner powers that turn a "verified" sale contract into a caution case.
RISK_WORDS = ("withdraw", "blacklist", "settax", "setfee", "rescue",
              "sweep", "drain")


def _families() -> dict:
    path = os.path.join(SALE_PROBE_DIR, "families.json")
    if os.path.exists(path):
        with open(path) as f:
            return json.load(f)
    return {}


def _run_calls(chain_key: str, rpc: str | None, calls: list) -> list:
    """Execute view calls via batch_read.py, 16 per batch (as sale-probe)."""
    results = []
    for i in range(0, len(calls), 16):
        chunk = {"chain": chain_key, "calls": calls[i:i + 16]}
        if rpc:
            chunk["rpc"] = rpc
        with tempfile.NamedTemporaryFile(
                "w", suffix=".json", delete=False) as tf:
            json.dump(chunk, tf)
            spec_path = tf.name
        out = None
        try:
            r = subprocess.run([BATCH_PY, BATCH_READ, "--spec", spec_path,
                                "--mode", "batch"],
                               capture_output=True, text=True, timeout=180)
            out = json.loads(r.stdout)
        except Exception:
            out = None
        finally:
            os.unlink(spec_path)
        if out and out.get("results"):
            results.extend(out["results"])
        else:
            for c in chunk["calls"]:
                results.append({"label": c["label"], "ok": False,
                                "error": "batch failed"})
    return results


def _battery(contract: str, chain_key: str, rpc: str | None,
             abi: list) -> dict:
    """Run the ABI view battery + owner-power scan. Never raises."""
    import sale_probe
    fp, nf = sale_probe.fingerprint(abi)
    fam = _families().get(fp)
    spec, manual = sale_probe.build_spec(chain_key, contract, abi)
    reads = _run_calls(chain_key, rpc, spec["calls"])
    ok_reads = [r for r in reads if r.get("ok")]

    flags = []
    names = [f.get("name", "") for f in abi if f.get("type") == "function"]
    risky = sorted({n for n in names
                    if any(w in n.lower() for w in RISK_WORDS)})
    if risky:
        flags.append("owner-power functions present: " + ", ".join(risky))
    pausers = sorted({n for n in names if "pause" in n.lower()})
    if pausers:
        flags.append("pausable by owner: " + ", ".join(pausers))

    state = {}
    for r in ok_reads:
        label = r["label"].split("[")[0]
        if label in ("owner", "paused", "totalSupply", "saleOpen",
                     "claimsOpen", "mintOpen", "price", "cost", "mintPrice"):
            state[label] = r.get("value")
    if str(state.get("paused")).lower() == "true":
        flags.append("sale is currently paused")

    return {
        "fingerprint": fp,
        "function_count": nf,
        "family": fam["name"] if fam else None,
        "family_notes": fam["notes"] if fam else None,
        "calls": len(reads),
        "calls_ok": len(ok_reads),
        "manual_functions": manual,
        "state": state,
        "reads": reads,
    }, flags


def verify(contract: str, chain: str = "bsc") -> dict:
    key = chain.lower()
    chain_id = CHAIN_IDS.get(key)
    if chain_id is None:
        raise ValueError(f"unknown chain name: {chain!r} "
                         f"(known: {sorted(CHAIN_IDS)})")
    import sale_probe  # imported lazily so module import never fails hard
    s = sale_probe.sourcify(chain_id, contract)
    match = s.get("match")
    dep = s.get("deployment") or {}
    deployer = dep.get("deployer")

    result = {
        "contract": contract,
        "chain": chain,
        "chain_id": chain_id,
        "sourcify_match": match,
        "deployer": deployer,
        "fingerprint": None,
        "function_count": None,
        "family": None,
        "battery": None,
        "flags": [],
        "verdict": None,
        "reasons": [],
    }
    if not match:
        result["verdict"] = "BAD"
        result["reasons"] = ["no sourcify match: contract unverified, "
                             "gate (a) failed"]
        return result

    result["reasons"].append(f"sourcify {match}")
    if deployer:
        result["reasons"].append(f"deployer: {deployer}")

    chain_key, rpc = BATCH_CHAIN[key]
    battery, flags = _battery(contract, chain_key, rpc, s.get("abi") or [])
    result["battery"] = battery
    result["fingerprint"] = battery["fingerprint"]
    result["function_count"] = battery["function_count"]
    result["family"] = battery["family"]
    result["flags"] = flags
    result["reasons"].append(
        f"battery: {battery['calls_ok']}/{battery['calls']} view reads ok, "
        f"{battery['function_count']} functions, fingerprint "
        f"{battery['fingerprint']}")
    if battery["family"]:
        result["reasons"].append(
            f"known family: {battery['family']} — {battery['family_notes']}")
    else:
        result["reasons"].append("unknown contract family: source review "
                                 "still required")
    for k, v in battery["state"].items():
        result["reasons"].append(f"state {k} = {v}")
    for f in flags:
        result["reasons"].append(f"flag: {f}")
    if battery["manual_functions"]:
        result["reasons"].append(
            f"{len(battery['manual_functions'])} view functions need "
            "manual arguments (not auto-probed)")

    if match == "partial_match":
        result["verdict"] = "POTENSIAL"
    elif flags or battery["calls_ok"] < battery["calls"]:
        result["verdict"] = "POTENSIAL"
    else:
        result["verdict"] = "GOOD"
    return result
