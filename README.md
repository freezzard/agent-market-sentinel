# Agent Market Sentinel

An AI agent that discovers new agent-token markets on Uniswap, verifies their
contracts before trusting them, and only acts inside strict, pre-cleared
execution guardrails. Built for **ETHGlobal Agentic Markets** (Dec 2026) on the
Continuity Track, extending the author's existing open-source agent tooling.

## Why

Agent tokens launch constantly. Most discovery tools stop at "new pool found".
Sentinel adds the two steps that matter before any action: independent
contract verification, and an execution gate that refuses anything that was
not pre-cleared.

## Pipeline

1. **Discover** — `src/sentinel/discovery.py`
   Reads new pools and prices for agent tokens via the Uniswap API plus
   on-chain reads. Output: candidate list with price, liquidity, pool fee.

2. **Verify** — `src/sentinel/verify.py`
   Wraps the author's `sale-probe` verifier: Sourcify source match first, then
   a battery of read-only calls from the real ABI (deployer, price/quota,
   traps). Output: verdict GOOD / POTENSIAL / BAD with recorded reasons and
   USD figures.

3. **Guard** — `src/sentinel/guard.py`
   The `mint_race` execution doctrine as a gate: an action is allowed only for
   pre-cleared targets, value 0 for free mints, clean preview, no extra
   approvals or signatures. Everything else becomes an alert, never a
   transaction.

## Demo flow

Discover one new agent pool → verify its contract → print verdict with USD
numbers → execute or hold, decided by the guard. Read-only end to end unless a
target is pre-cleared; no user funds are ever at risk in the demo.

## Status

Scaffold created 3 Dec 2026. Build window 3–6 Dec 2026; submission deadline
7 Dec 00:00 WIB (Asia/Jakarta). See `SUBMISSION.md` for the checklist and
`docs/BUILD-LOG.md` for progress.

## License

MIT
