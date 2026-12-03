# ETHGlobal Agentic Markets — Submission Checklist

- Event: ETHGlobal Agentic Markets, Continuity Track, solo hacker.
- Dashboard: project submissions due Mon 7 Dec 2026 00:00 WIB (Asia/Jakarta).
  Internal target: submit by 6 Dec 20:00 WIB.
- Prizes targeted: Uniswap Foundation $5,000 (Uniswap API is the discovery
  layer); finalist pool 1,000 USDC per person. ENS / Hedera interest noted in
  the application.

## Checklist

- [x] Repo created: freezzard/agent-market-sentinel
- [ ] Discovery module reads a live Uniswap pool end to end
- [ ] Verify module returns a verdict for a real contract
- [ ] Guard module blocks a non-cleared target in a test
- [ ] One full demo run recorded (terminal capture or video)
- [ ] README final: what it does, how to run, architecture, demo link
- [ ] Project created on the ETHGlobal dashboard and linked to this repo
- [ ] Submission sent before 6 Dec 20:00 WIB

## Rules kept

- Read-only by default; execution only inside the mint_race guardrails.
- No private keys, seeds, or credentials in this repo, ever.
