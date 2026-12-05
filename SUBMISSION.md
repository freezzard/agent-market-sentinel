# ETHGlobal Agentic Markets — Submission Checklist

- Event: ETHGlobal Agentic Markets, Continuity Track, solo hacker.
- Dashboard: project submissions due Mon 7 Dec 2026 00:00 WIB (Asia/Jakarta).
  Internal target: submit by 6 Dec 20:00 WIB.
- Prizes targeted: Uniswap Foundation $5,000 (Uniswap API is the discovery
  layer); finalist pool 1,000 USDC per person. ENS / Hedera interest noted in
  the application.

## Checklist

- [x] Repo created: freezzard/agent-market-sentinel
- [x] Discovery module reads a live Uniswap pool end to end (3 Dec: 20 real
      candidates via GeckoTerminal; Uniswap API key-gated, on-chain fallback
      armed — see docs/BUILD-LOG.md)
- [x] Verify module returns a verdict for a real contract (3 Dec: GOOD for
      the Base V3 factory, BAD for an unverified new token)
- [x] Guard module blocks a non-cleared target in a test (3 Dec: both block
      cases return False, cleared case returns True)
- [x] One full demo run recorded (terminal capture or video)
      (5 Dec: docs/demo-run-2026-12-05.txt — 20 pools discovered,
      top 5 verified 2 GOOD / 3 BAD, guard blocked all, control GOOD)
- [x] README final: what it does, how to run, architecture, demo link
      (5 Dec)
- [x] Project created on the ETHGlobal dashboard and linked to this repo
      (5 Dec: "AgentMarketSentinel", repo attached as Primary, Uniswap
      Foundation prize selected)
- [x] Submission sent before 6 Dec 20:00 WIB
      (SUBMITTED 5 Dec 2026 ±09:52 WIB — a full day ahead of the internal
      target. Checklist 6 of 6 complete; media v2 per Pickle's Markas
      design spec: logo, banner, 3 annotated screenshots, demo video
      2m45s 720p. Public showcase:
      https://ethglobal.com/showcase/agentmarketsentinel-6rp44)

## Rules kept

- Read-only by default; execution only inside the mint_race guardrails.
- No private keys, seeds, or credentials in this repo, ever.
