"""Discovery: find new candidate pools, read-only, keyless-first.

Source order (first source that yields candidates wins; every attempt is
recorded in LAST_ATTEMPTS and each candidate carries its `source`):

1. `uniswap_api`   — official Uniswap Trading API
                     (trade-api.gateway.uniswap.org), key read at runtime
                     from a local 0600 file outside this repo. Verified live
                     2026-12-03 (HTTP 200 quote). It is a quote API, so this
                     leg anchors the ETH price; pool listing comes from
                     legs 2-3.
2. `onchain_base_v3` — raw eth_getLogs of PoolCreated on the Uniswap V3
                     factory on Base via the public RPC (mainnet.base.org).
                     Pure-stdlib JSON-RPC + a small pure-Python Keccak-256
                     (no web3/eth_utils on this VM). No USD price/liquidity
                     from logs alone, so those fields are None here.
3. `geckoterminal` — GeckoTerminal public API, /networks/<net>/new_pools,
                     filtered to pools whose dex id starts with "uniswap".
                     Keyless; carries price USD, liquidity (reserve) USD and
                     the fee tier in the pair name.

Candidate schema:
  {pool, base_token, quote_token, pair_name, chain, dex,
   price_usd, liquidity_usd, fee_pct, created_at, source}
"""

import json
import os
import urllib.request

UA = {"User-Agent": "agent-market-sentinel/0.1", "Accept": "application/json"}
TIMEOUT = 30

LAST_ATTEMPTS: list[dict] = []

# ---------------------------------------------------------------- Keccak-256
# Minimal pure-Python Keccak-256 (Keccak-f[1600], rate 136, suffix 0x01).
# Needed for event topic hashes; hashlib.sha3_256 is NOT Ethereum Keccak.

_RC = [
    0x0000000000000001, 0x0000000000008082, 0x800000000000808A,
    0x8000000080008000, 0x000000000000808B, 0x0000000080000001,
    0x8000000080008081, 0x8000000000008009, 0x000000000000008A,
    0x0000000000000088, 0x0000000080008009, 0x000000008000000A,
    0x000000008000808B, 0x800000000000008B, 0x8000000000008089,
    0x8000000000008003, 0x8000000000008002, 0x8000000000000080,
    0x000000000000800A, 0x800000008000000A, 0x8000000080008081,
    0x8000000000008080, 0x0000000080000001, 0x8000000080008008,
]
_RHO = [
    [0, 36, 3, 41, 18], [1, 44, 10, 45, 2], [62, 6, 43, 15, 61],
    [28, 55, 25, 21, 56], [27, 20, 39, 8, 14],
]
_MASK = (1 << 64) - 1


def _rol(x, n):
    return ((x << n) | (x >> (64 - n))) & _MASK if n else x


def _keccak_f1600(s):
    for rc in _RC:
        c = [s[x] ^ s[x + 5] ^ s[x + 10] ^ s[x + 15] ^ s[x + 20] for x in range(5)]
        d = [c[(x - 1) % 5] ^ _rol(c[(x + 1) % 5], 1) for x in range(5)]
        for x in range(5):
            for y in range(5):
                s[x + 5 * y] ^= d[x]
        b = [0] * 25
        for x in range(5):
            for y in range(5):
                b[y + 5 * ((2 * x + 3 * y) % 5)] = _rol(s[x + 5 * y], _RHO[x][y])
        for x in range(5):
            for y in range(5):
                s[x + 5 * y] = b[x + 5 * y] ^ (
                    (~b[(x + 1) % 5 + 5 * y]) & b[(x + 2) % 5 + 5 * y])
        s[0] ^= rc


def keccak256(data: bytes) -> bytes:
    rate = 136
    padded = bytearray(data)
    padded.append(0x01)
    while len(padded) % rate != rate - 1:
        padded.append(0x00)
    padded.append(0x80)
    state = [0] * 25
    for off in range(0, len(padded), rate):
        block = padded[off:off + rate]
        for i in range(rate // 8):
            state[i] ^= int.from_bytes(block[8 * i:8 * i + 8], "little")
        _keccak_f1600(state)
    out = bytearray()
    for i in range(4):
        out += state[i].to_bytes(8, "little")
    return bytes(out[:32])


POOL_CREATED_TOPIC = "0x" + keccak256(
    b"PoolCreated(address,address,uint24,int24,address)").hex()

# ---------------------------------------------------------------- HTTP / RPC

def _http_json(url, payload=None):
    data = json.dumps(payload).encode() if payload is not None else None
    headers = dict(UA)
    if data:
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, headers=headers,
                                 method="POST" if data else "GET")
    with urllib.request.urlopen(req, timeout=TIMEOUT) as r:
        return json.loads(r.read().decode())


def _rpc(url, method, params):
    out = _http_json(url, {"jsonrpc": "2.0", "id": 1, "method": method,
                           "params": params})
    if "error" in out:
        raise RuntimeError(f"RPC {method}: {out['error']}")
    return out["result"]


# ---------------------------------------------------------------- sources

KEY_FILE = os.environ.get(
    "UNISWAP_API_KEY_FILE",
    os.path.expanduser("~/.config/agent-sentinel/uniswap.key"))
GATEWAY = "https://trade-api.gateway.uniswap.org/v1/quote"
ETH_NATIVE = "0x0000000000000000000000000000000000000000"
USDC_MAINNET = "0xA0b86991c6218b36c1d19D4a2e9Eb0cE3606eB48"
QUOTE_SWAPPER = "0xa6435B7c53499e639AF26dC275E62718cac84e97"


def _from_uniswap_api(limit):
    """Official Uniswap Trading API (gateway), key from a local 0600 file.

    The key never lives in this repo: it is read at runtime from KEY_FILE
    (default ~/.config/agent-sentinel/uniswap.key). The Trading API is a
    quote API, not a pool-listing API, so this leg returns one live
    ETH->USDC quote as the official-API price anchor; pool discovery
    itself comes from the on-chain / GeckoTerminal legs below.
    """
    with open(KEY_FILE) as f:
        key = f.read().strip()
    body = {
        "tokenIn": ETH_NATIVE, "tokenOut": USDC_MAINNET,
        "tokenInChainId": 1, "tokenOutChainId": 1,
        "amount": "1000000000000000", "type": "EXACT_INPUT",
        "swapper": QUOTE_SWAPPER,
    }
    req = urllib.request.Request(
        GATEWAY, data=json.dumps(body).encode(),
        headers={"x-api-key": key, "Content-Type": "application/json",
                 "Accept": "application/json",
                 "x-universal-router-version": "2.0"},
        method="POST")
    with urllib.request.urlopen(req, timeout=TIMEOUT) as r:
        data = json.loads(r.read().decode())
    out_amount = int(data["quote"]["output"]["amount"])
    return [{
        "source": "uniswap_api",
        "chain": "ethereum",
        "dex": "uniswap",
        "pool": None,
        "base_token": USDC_MAINNET,
        "quote_token": ETH_NATIVE,
        "price_usd": out_amount / 1e6 / 0.001,
        "liquidity_usd": None,
        "fee": None,
        "note": "official Trading API quote anchor: 0.001 ETH -> USDC",
    }]


BASE_RPCS = ["https://mainnet.base.org", "https://base-rpc.publicnode.com",
             "https://base.llamarpc.com"]
V3_FACTORY_BASE = "0x33128a8fC17869897dcE68Ed026d694621f6FDfD"


def _from_onchain_base_v3(limit):
    """PoolCreated logs from the Uniswap V3 factory on Base, newest first."""
    logs = None
    last_err = None
    for rpc_url in BASE_RPCS:
        try:
            head = int(_rpc(rpc_url, "eth_blockNumber", []), 16)
            for span in (2000, 500, 100):
                try:
                    logs = _rpc(rpc_url, "eth_getLogs", [{
                        "address": V3_FACTORY_BASE,
                        "topics": [POOL_CREATED_TOPIC],
                        "fromBlock": hex(head - span),
                        "toBlock": hex(head),
                    }])
                    break
                except Exception as e:
                    last_err = e
            if logs is not None:
                break
        except Exception as e:
            last_err = e
    if logs is None:
        raise RuntimeError(f"all Base RPC endpoints failed: {last_err}")
    if not logs:
        raise RuntimeError("no PoolCreated logs in scanned window")
    cands = []
    for log in reversed(logs[-limit:]):
        topics = log["topics"]
        token0 = "0x" + topics[1][-40:]
        token1 = "0x" + topics[2][-40:]
        fee_raw = int(topics[3], 16)
        pool = "0x" + log["data"][-40:]
        cands.append({
            "pool": pool,
            "base_token": token0,
            "quote_token": token1,
            "pair_name": None,
            "chain": "base",
            "dex": "uniswap-v3",
            "price_usd": None,
            "liquidity_usd": None,
            "fee_pct": fee_raw / 10000.0,
            "created_at": None,
            "block": int(log["blockNumber"], 16),
            "source": "onchain_base_v3",
        })
    return cands


def _from_geckoterminal(limit):
    """GeckoTerminal new_pools on Base + Ethereum, Uniswap dexes only."""
    cands = []
    for net in ("base", "eth"):
        out = _http_json(
            f"https://api.geckoterminal.com/api/v2/networks/{net}/new_pools?page=1")
        for p in out.get("data", []):
            dex = p["relationships"]["dex"]["data"]["id"]
            if not dex.startswith("uniswap"):
                continue
            a = p["attributes"]
            fee_pct = None
            name = a.get("name") or ""
            if name.rstrip().endswith("%"):
                try:
                    fee_pct = float(name.rsplit(" ", 1)[-1].rstrip("%"))
                except ValueError:
                    fee_pct = None
            base_id = p["relationships"]["base_token"]["data"]["id"]
            quote_id = p["relationships"]["quote_token"]["data"]["id"]
            # ids look like "base_0xabc..." — the address already carries 0x.
            cands.append({
                "pool": a["address"],
                "base_token": base_id.split("_", 1)[-1],
                "quote_token": quote_id.split("_", 1)[-1],
                "pair_name": name,
                "chain": net,
                "dex": dex,
                "price_usd": (float(a["base_token_price_usd"])
                              if a.get("base_token_price_usd") else None),
                "liquidity_usd": (float(a["reserve_in_usd"])
                                  if a.get("reserve_in_usd") else None),
                "fee_pct": fee_pct,
                "created_at": a.get("pool_created_at"),
                "source": "geckoterminal",
            })
            if len(cands) >= limit:
                return cands
    return cands


_SOURCES = [
    ("uniswap_api", _from_uniswap_api),
    ("onchain_base_v3", _from_onchain_base_v3),
    ("geckoterminal", _from_geckoterminal),
]


def discover(limit: int = 20) -> list[dict]:
    """Merge candidates from every live source that answers.

    The uniswap_api leg contributes its price anchor; the pool legs
    contribute the candidate list. Attempts are recorded in LAST_ATTEMPTS.
    """
    LAST_ATTEMPTS.clear()
    merged: list[dict] = []
    for name, fn in _SOURCES:
        try:
            cands = fn(limit)
        except Exception as e:  # source unavailable: record and continue
            LAST_ATTEMPTS.append({"source": name, "ok": False,
                                  "error": str(e)[:200]})
            continue
        if cands:
            LAST_ATTEMPTS.append({"source": name, "ok": True,
                                  "count": len(cands)})
            merged.extend(cands)
        else:
            LAST_ATTEMPTS.append({"source": name, "ok": False,
                                  "error": "empty result"})
    return merged[:limit] if merged else []
