# scatterbeat-pf-verify

**Version 0.1.0**

Local verification tools for Scatterbeat provably fair math files.

After steps 1–2 on the [Level 2 verification page](https://provably-fair.scatterbeat.com/), use this tool on your machine for **step 3** (and optionally **step 4**) — without trusting our servers for the lookup/books math.

## What runs where

| Step | What | Where |
|------|------|--------|
| 1 | Server seed hash | L2 (browser) |
| 2 | `rand` from seeds + nonce | L2 (calculator API) |
| 3 | `rand` → `simulationId` | **This tool** + downloaded lookup CSV |
| 4 | Scenario / events | L2 replay links; optional **books** check here |

## Requirements

- Python **3.10+** (on macOS use `python3`, not `python`)
- For books: `zstd` in PATH **or** `pip install zstandard` (included in `requirements.txt`)

## Install

### Players

Download [scatterbeat-pf-verify.zip for v0.1.0](https://github.com/herebygame/scatterbeat-pf-verify/releases/download/v0.1.0/scatterbeat-pf-verify.zip). You can inspect the [source for this release](https://github.com/herebygame/scatterbeat-pf-verify/tree/v0.1.0). Extract the ZIP, then run the following commands from the directory containing the extracted folder.

```bash
cd scatterbeat-pf-verify
python3 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

### Clone the release

```bash
git clone --branch v0.1.0 https://github.com/herebygame/scatterbeat-pf-verify.git
cd scatterbeat-pf-verify
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install -e ".[dev]"
```

## Usage — `verify` (recommended)

One subcommand. Pass **only the files you downloaded** — checks run automatically:

| Arguments | Verification |
|-----------|--------------|
| `--table` + `--rand` | Lookup: optional hash → `rand` → `simulationId` |
| `--books` + `--expected-id` | Books: optional hash → scenario exists, optional `payoutMult` |
| Both | Full: lookup + books + `payoutMult` cross-check |

Replace `base` with your bet **mode** (`base`, `feature`, `super_feature`).

### Step 3 — lookup only

```bash
python3 -m scatterbeat_pf_verify verify \
  --table ./lookUpTable_base_0.csv \
  --rand 207235272170615 \
  --expected-id 190084 \
  --lookup-sha256 2955951aa50a03943aa4f255235abb5289a54bf5ea310553d74938162bf515ef
```

Success: exit code `0`, output includes `simulationId: OK` and `All checks passed.`

### Step 4 — books only

```bash
python3 -m scatterbeat_pf_verify verify \
  --books ./books_base.jsonl.zst \
  --expected-id 190084 \
  --books-sha256 <books hash from L2 commitments> \
  --expected-pm <verification.payoutMultiplier from bet card>
```

`--expected-pm` is optional but recommended.

### Full verification

```bash
python3 -m scatterbeat_pf_verify verify \
  --table ./lookUpTable_base_0.csv \
  --rand 207235272170615 \
  --expected-id 190084 \
  --lookup-sha256 <lookup hash> \
  --books ./books_base.jsonl.zst \
  --books-sha256 <books hash> \
  --expected-pm <payoutMultiplier>
```

Success: `Full verification passed.`

Add `--json` to print the full books row after checks pass.

## Other commands

| Command | Purpose |
|---------|---------|
| `verify` | Lookup only, books only, or both |
| `lookup` | Step 3 only (`--table`, `--rand`, `--expected-id`, `--expected-sha256`) |
| `books` | Step 4 only (`--books`, `--id`, `--expected-sha256`, `--expected-pm`) |
| `hash` | Print or verify SHA-256 of any file |

```bash
python3 -m scatterbeat_pf_verify --help
python3 -m scatterbeat_pf_verify verify --help
```

## Inputs cheat sheet

| Parameter | CLI flag | Source |
|-----------|----------|--------|
| Lookup CSV | `--table` | L2 → Download CSV (match bet **mode**) |
| Books file | `--books` | L2 → Download Books (`.jsonl.zst`, compressed) |
| Lookup hash | `--lookup-sha256` | L2 commitments |
| Books hash | `--books-sha256` | L2 commitments (**hash of compressed file**) |
| `rand` | `--rand` | L2 step 2 or `verification.rand` on bet card |
| `simulationId` | `--expected-id` | Bet card / history |
| `payoutMultiplier` | `--expected-pm` | Bet card `verification.payoutMultiplier` |

Math files must match the **math version** from commitments when the bet was placed.

## Exit codes

| Code | Meaning |
|------|---------|
| `0` | All requested checks passed |
| `1` | Verification failed (mismatch) |
| `2` | Usage error or missing file |

## Not covered yet

- **Steps 1–2 offline** (HMAC seeds → `rand`) — use L2 calculator; `draw` subcommand planned for v0.2.
- **Visual replay** — use L2 replay links or in-game replay.

Full walkthrough: [VERIFY.md](VERIFY.md).

## Development

```bash
pip install pytest zstandard
PYTHONPATH=. pytest
```

Or with pip 22+:

```bash
pip install -e ".[dev]"
pytest
```

## License

MIT — see [LICENSE](LICENSE).
