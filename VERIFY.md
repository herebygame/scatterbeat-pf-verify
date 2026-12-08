# Full verification walkthrough

This guide matches the Scatterbeat **Level 2** provably fair flow (§8 in the player guide).

**Tool version:** 0.1.0 — available on the [Scatterbeat verification page](https://provably-fair.scatterbeat.com/).

## Overview

```
Seeds + nonce  →  rand  →  simulationId  →  events (replay)
   (L2 web)      (L2)      (this tool)      (L2 replay / books)
```

This tool covers **step 3** on your machine. Steps 1–2 use the L2 calculator today.

## 1. Open L2 verification

Open the provably fair page linked from the in-game calculator (“Full verification ↗”).

Fill in:

- Game
- Bet public ID (or use a deep link)
- Server seed (after rotation) and server seed hash (before rotation)
- Client seed and nonce from the bet card

Run **Steps 1–2** on the page. Note:

- `rand` (large decimal integer)
- `simulationId` on the bet card
- `mode` (BASE / FEATURE / SUPER_FEATURE)
- `mathVersion` and file hashes from **Commitments**

## 2. Download math files

From L2, download the lookup CSV and (optionally) books for the correct **mode**:

| Mode | Lookup file | Books file |
|------|-------------|------------|
| BASE | `lookUpTable_base_0.csv` | `books_base.jsonl.zst` |
| FEATURE | `lookUpTable_feature_0.csv` | `books_feature.jsonl.zst` |
| SUPER_FEATURE | `lookUpTable_super_feature_0.csv` | `books_super_feature.jsonl.zst` |

**Important:** Files must match the **math version** shown in commitments when the bet was placed.

## 3. Download the verifier

Download [the v0.1.0 ZIP](https://github.com/herebygame/scatterbeat-pf-verify/releases/download/v0.1.0/scatterbeat-pf-verify.zip), or use **Download ZIP** in the commitments section. Extract it and open a terminal in the directory containing the extracted folder.

```bash
cd scatterbeat-pf-verify
python3 -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

## 4–6. Verify with one command

Use `verify` and pass only the files you downloaded:

**Lookup only** — step 3 (`rand` → simulationId):

```bash
python3 -m scatterbeat_pf_verify verify \
  --table ./lookUpTable_base_0.csv \
  --rand <rand from step 2> \
  --expected-id <simulationId from bet card> \
  --lookup-sha256 <lookup hash from commitments>
```

**Books only** — step 4 (scenario + optional payoutMult):

```bash
python3 -m scatterbeat_pf_verify verify \
  --books ./books_base.jsonl.zst \
  --expected-id <simulationId> \
  --books-sha256 <books hash> \
  --expected-pm <verification.payoutMultiplier>
```

**Full** — lookup + books + cross-check payoutMult:

```bash
python3 -m scatterbeat_pf_verify verify \
  --table ./lookUpTable_base_0.csv \
  --rand <rand> \
  --expected-id <simulationId> \
  --lookup-sha256 <lookup hash> \
  --books ./books_base.jsonl.zst \
  --books-sha256 <books hash> \
  --expected-pm <payoutMultiplier>
```

Add `--json` to print the full books row. SHA-256 of books is always the **compressed** `.jsonl.zst` file.

**Success:** exit code 0, `All checks passed` or `Full verification passed`.

## Troubleshooting

| Symptom | Likely cause |
|---------|----------------|
| sha256 mismatch | Wrong file, incomplete download, or wrong math version |
| simulationId mismatch | Wrong mode CSV, or bet used different math than downloaded files |
| rand out of range | Wrong `totalWeight W` context — use rand from L2, not hand-calculated |
| books not found | Wrong mode file or typo in simulation ID |
| `No module named scatterbeat_pf_verify` | Run commands from inside `scatterbeat-pf-verify/` |

## What this does not verify (yet)

- HMAC draw (seeds → rand) — use L2 calculator; offline `draw` subcommand planned for v0.2
- Visual replay — use L2 replay link or in-game replay API
