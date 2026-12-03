"""Verify: wrap the sale-probe verifier (Sourcify match + ABI view battery).

Read-only. Returns a verdict dict: GOOD / POTENSIAL / BAD with reasons and
USD figures. The verifier itself lives in the author's sale-probe tooling and
is imported/vendored during the build window; see docs/BUILD-LOG.md.
"""


def verify(contract: str, chain: str = "bsc") -> dict:
    raise NotImplementedError("verify module: build in progress")
