# Agent Market Sentinel

An AI agent that discovers new agent-token markets on Uniswap, verifies their
contracts before trusting them, and only acts inside strict, pre-cleared
execution guardrails. Built for **ETHGlobal Agentic Markets** (Dec 2026) on the
Continuity Track, extending the author's existing open-source agent tooling
(the `sale-probe` verifier and the `mint_race` execution doctrine, both in
production use since Oct–Nov 2026).

## Why

Agent tokens launch constantly. Most discovery tools stop at "new pool found".
Sentinel adds the two steps that matter before any action: independent
contract verification, and an execution gate that refuses anything that was
not pre-cleared.

## Pipeline

1. **Discover** — `src/sentinel/discovery.py`
   Three merged legs: the official Uniswap API (a live ETH→USDC quote as
   price anchor, via `x-api-key` on the trade-api gateway), raw on-chain
   `PoolCreated` logs from the Uniswap V3 factory on Base, and GeckoTerminal
   new pools filtered to Uniswap DEXes on Base + Ethereum. Output: candidate
   list with pool, token, price, liquidity, pool fee.

2. **Verify** — `src/sentinel/verify.py`
   The author's `sale-probe` verifier, wired in full:
   - Gate (a): Sourcify source match + deployer. Unverified = rejected.
   - ABI battery: every view/pure function from the contract's real ABI is
     executed as batched read-only calls (owner, paused, supply, price/cost,
     sale state), the ABI is fingerprinted and matched against a registry of
     known contract families, and the full ABI is scanned for owner powers
     (withdraw, blacklist, tax setters, pause, rescue-style functions).
   Output: verdict GOOD / POTENSIAL / BAD with recorded reasons.

3. **Guard** — `src/sentinel/guard.py`
   The `mint_race` execution doctrine as a gate: an action is allowed only
   for pre-cleared targets, value 0 for free mints, clean preview, no extra
   approvals or signatures. Everything else becomes an alert, never a
   transaction. In the demo, nothing discovered live is pre-cleared, so every
   action is blocked with its reason — that is the guard working as designed.

## Run it

```bash
# Prerequisites: Python 3.12 with pycryptodome + requests (the batch-read
# venv in the author's tooling provides them), and checkouts of the author's
# sale-probe and batch-read tools alongside this repo.
export PYTHONPATH=src
export UNISWAP_API_KEY_FILE=~/.config/agent-sentinel/uniswap.key  # optional
python -m sentinel.main          # live demo: discover -> verify -> guard
python -m sentinel.main 2>/dev/null | head -50
```

Read-only end to end: no keys, no signatures, no transactions. The Uniswap
API key is read from a file outside the repo at runtime and is never printed
or committed.

## Demo

Full live run recorded 5 Dec 2026: [docs/demo-run-2026-12-05.txt](docs/demo-run-2026-12-05.txt)

- 1 Uniswap API price anchor + 20 fresh pools discovered (Base + Ethereum).
- Top 5 pool tokens verified with the full battery: 2 GOOD (fully verified
  ERC-20s, battery 5/5 reads ok), 3 BAD (no Sourcify match, gate (a) failed).
- Guard blocked every action: no live discovery is pre-cleared.
- Control check: the Uniswap V3 factory on Base verifies GOOD, as expected.

## Status

Build complete 5 Dec 2026; submission deadline 7 Dec 2026 00:00 WIB
(Asia/Jakarta). See `SUBMISSION.md` for the checklist and
`docs/BUILD-LOG.md` for the build history.

## License

MIT
