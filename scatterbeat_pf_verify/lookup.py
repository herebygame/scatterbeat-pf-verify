from __future__ import annotations

import bisect
import csv
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class LookupResult:
    simulation_id: int
    payout_multiplier: int
    row: int
    total_weight: int


def parse_int(s: str, *, label: str = "value") -> int:
    cleaned = s.strip().replace("_", "").replace(" ", "")
    try:
        return int(cleaned, 10)
    except ValueError as e:
        raise ValueError(f"invalid {label}: {s!r}") from e


def load_lookup(path: str | Path) -> tuple[list[int], list[int], list[int]]:
    """Load lookUpTable CSV: simulationId, weight, payoutMultiplier."""
    ids: list[int] = []
    weights: list[int] = []
    pms: list[int] = []
    path = Path(path)
    with path.open(newline="", encoding="utf-8") as f:
        for row_idx, row in enumerate(csv.reader(f)):
            if len(row) < 3:
                continue
            try:
                sid = int(row[0])
                w = int(row[1])
                pm = int(row[2])
            except ValueError as e:
                raise ValueError(f"{path}:{row_idx + 1}: bad row {row!r}: {e}") from e
            if w <= 0:
                raise ValueError(f"{path}:{row_idx + 1}: zero weight for id={sid}")
            ids.append(sid)
            weights.append(w)
            pms.append(pm)
    if not ids:
        raise ValueError(f"{path}: empty lookUpTable")
    prefix: list[int] = []
    total = 0
    for w in weights:
        total += w
        prefix.append(total)
    return ids, prefix, pms


def id_at_rand(ids: list[int], prefix: list[int], pms: list[int], rand: int) -> LookupResult:
    """Map rand in [0, W) to simulation id (same binary search as the game server)."""
    w = prefix[-1]
    if rand < 0 or rand >= w:
        raise ValueError(f"rand {rand} out of range [0, {w})")
    idx = bisect.bisect_right(prefix, rand)
    if idx >= len(ids):
        raise RuntimeError("internal: sample index out of range")
    return LookupResult(
        simulation_id=ids[idx],
        payout_multiplier=pms[idx],
        row=idx,
        total_weight=w,
    )


def lookup_rand(path: str | Path, rand: int) -> LookupResult:
    ids, prefix, pms = load_lookup(path)
    return id_at_rand(ids, prefix, pms, rand)
