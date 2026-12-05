# Build Log

## 2026-12-03 (WIB)

- Scope frozen: Agent Market Sentinel (discover → verify → guard), reusing
  sale-probe verification and the mint_race execution doctrine; discovery is
  the only new module (Uniswap API).
- Repo scaffold created: README, submission checklist, module stubs.
- Participant fully confirmed on the ETHGlobal dashboard (stake done, Hacker
  Pack claimed, Continuity Track selected).
- Next: Uniswap API read test from the build machine, then discovery module.

## 2026-12-03 evening (WIB) — official Uniswap API connected

Measured:
- Uniswap Developer Platform account created (rezadronne@gmail.com, profile
  Fahmi Reza / team freezzard); API key "agent-market-sentinel" issued
  20:06 WIB, 6 RPS limit. The key value never entered chat, logs, or this repo.
- Key stored as a local file with mode 0600 outside the repo
  (~/.config/agent-sentinel/uniswap.key); discovery reads it at runtime via
  UNISWAP_API_KEY_FILE. Two attempts to store it in the hosted vault card
  failed at the card's automatic check (gateway only answers full POST quote
  calls), so the user supplied the key as a file instead.
- First real call: POST trade-api.gateway.uniswap.org/v1/quote returned
  HTTP 200 — 0.001 ETH -> 1.562050 USDC, gas fee USD 2.89. Key proven valid.
- discovery.discover() now merges sources instead of first-wins:
  uniswap_api OK (1 price anchor, ETH = $1,562.05), geckoterminal OK
  (6 pool candidates in the test run), onchain_base_v3 empty window
  (no PoolCreated logs, recorded as an attempt, not an error).
- main.run fixed: it referenced a "contract" field no source emits; it now
  verifies base_token and treats the API anchor as a non-candidate row.

Not yet known / next:
- Full sale-probe battery (ABI reads) still to be wired into verify.
- Demo run recording still to be produced.

## 2026-12-03 malam (WIB) — build kickoff, perintah Mas "GO jalankan Agent-Sentinel" 19:57

### Dibangun

- `discovery.py` v0: tiga sumber berurutan — (1) Uniswap API resmi,
  (2) bacaan on-chain PoolCreated factory Uniswap V3 di Base via RPC publik
  (JSON-RPC stdlib + Keccak-256 Python murni, diverifikasi terhadap vektor
  uji resmi: string kosong dan topik Transfer), (3) GeckoTerminal
  new_pools (Base + Ethereum) difilter dex Uniswap. Kandidat pertama yang
  hidup dari sumber mana pun dipakai; semua percobaan tercatat di
  `LAST_ATTEMPTS` dan tiap kandidat membawa nama sumbernya.
- `verify.py` v0: gerbang (a) sale-probe, dipanggil lewat import
  `sale_probe.sourcify()` (sale-probe tidak diubah). Vonis: match penuh
  Sourcify = GOOD, partial_match = POTENSIAL, tanpa match = BAD.
- Uji guard dijalankan terhadap `guard.py` yang sudah ada.

### Diukur (angka dari run live malam ini)

- Uniswap API resmi: TIDAK bisa dipakai — POST kosong membalas HTTP 409;
  payload quote membalas `ACCESS_DENIED` (butuh API key; tidak ada key).
- Run discovery pertama: ketiga sumber gagal sesaat — Uniswap 409, RPC Base
  429, GeckoTerminal 429 (rate limit IP egress bersama). Sesudah jeda ±45
  detik dan penambahan endpoint RPC cadangan (publicnode, llamarpc), run
  berikutnya berhasil.
- Sumber yang menjawab: **GeckoTerminal — 20 kandidat pool Uniswap nyata**
  (Base + Ethereum, termasuk uniswap-v4-base dan uniswap-v3-base), lengkap
  dengan harga USD, likuiditas USD, dan fee pool. Sampel mentah tersimpan di
  `docs/discovery-sample-2026-12-03.json`.
- Jalur on-chain: RPC menjawab, tetapi 0 log PoolCreated dalam jendela yang
  dipindai (rentang sampai 2.000 blok di tiga endpoint) — fallback berjalan
  sesuai desain.
- Bug ditemukan dan diperbaiki di run yang sama: parser id token
  GeckoTerminal menggandakan awalan 0x (alamat cacat 43 karakter); sesudah
  perbaikan, 0 alamat cacat dari 20 kandidat, sampel dibuat ulang.
- Verify, kontrol positif: factory Uniswap V3 Base
  0x33128a8fC17869897dcE68Ed026d694621f6FDfD → Sourcify "match", deployer
  0x7AC7499f3754B65CF9089db328ef51151a78EC00 → vonis GOOD.
- Verify, kandidat nyata: token QNTA 0xb200000000000000000000c6b3b6badfd844ee51
  (dari discovery, pool QNTA/ETH di Base) → Sourcify tanpa match → vonis BAD
  (gerbang (a) gagal). Kedua arah vonis terbukti jalan.
- Temuan format: field `match` Sourcify v2 terbaca "match" untuk kontrak
  terverifikasi penuh (bukan "exact_match"); pemetaan vonis disesuaikan dan
  diuji ulang.
- Guard test: aksi tidak pra-clearance → (False, "target not pre-cleared");
  aksi nilai bukan 0 → (False, "non-zero value not allowed by guard");
  aksi lolos semua syarat → (True, "cleared"). PASS.

### Disimpulkan

- Tanpa API key Uniswap, GeckoTerminal adalah sumber discovery praktis
  utama saat ini; jalur on-chain tetap berguna sebagai cadangan bebas
  pihak ketiga bila jendela bloknya sedang ramai.

### Belum diketahui / pekerjaan berikutnya

- Baterai penuh sale-probe (bacaan view dari ABI via batch-read) belum
  disambungkan ke verify.py — v0 baru gerbang (a) Sourcify + deployer.
- Filter "token agen" di discovery belum ada: kandidat saat ini semua pool
  Uniswap baru, belum disaring ke token bertema agen.
- Harga/likuiditas dari jalur on-chain masih kosong (None) — perlu bacaan
  slot0/reserve tambahan bila jalur itu yang menjawab.
- Repo GitHub freezzard/agent-market-sentinel belum dibuat (bagian Mas);
  belum ada push apa pun.

## Build 2 — 5 Dec 2026: full battery, demo, README final

- Verify now wires the FULL sale-probe battery (was gate (a) only):
  ABI fingerprint + known-family registry lookup, every view/pure call
  from the real ABI executed via batch-read (16 per batch), live sale
  state read back (owner / paused / totalSupply / price / cost), and an
  owner-power scan over the full ABI (withdraw, blacklist, setTax/setFee,
  rescue, sweep, drain, pause family).
- Verdict mapping v1: no Sourcify match = BAD; partial_match = POTENSIAL;
  full match + battery flags or incomplete reads = POTENSIAL; full match
  + clean battery = GOOD. (An earlier draft also required a known family
  for GOOD; dropped — the Uniswap V3 factory itself is not in the sale
  family registry, and full source verification is the real gate.)
- Base support: batch-read ships endpoint lists for BSC/ETH only, so
  Base calls go through a single-RPC override (base-rpc.publicnode.com).
  batch_read.py is executed with its own venv interpreter
  (pycryptodome lives there, not in system Python).
- Control re-check: Uniswap V3 factory on Base -> GOOD (battery 2/2).
- Demo run recorded (docs/demo-run-2026-12-05.txt): Uniswap API anchor +
  20 fresh pools discovered; top 5 verified — 2 GOOD, 3 BAD; guard
  blocked every action (nothing live is pre-cleared); control GOOD.
- README finalized: pipeline, run instructions, demo summary + link.
- Remaining: create the project on the ETHGlobal dashboard, link this
  repo, submit before 6 Dec 20:00 WIB.
