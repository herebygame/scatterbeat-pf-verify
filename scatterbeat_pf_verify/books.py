from __future__ import annotations

import csv
import io
import json
import shutil
import subprocess
from collections.abc import Iterator
from pathlib import Path
from typing import Any


class ZstLineReader:
    """Stream lines from a .jsonl.zst file."""

    def __init__(self, path: str | Path) -> None:
        self._path = Path(path)
        self._proc: subprocess.Popen[bytes] | None = None
        self._text: io.TextIOWrapper | None = None
        self._zstd_fallback: tuple[Any, Any] | None = None

    def __iter__(self) -> Iterator[str]:
        if shutil.which("zstd"):
            self._proc = subprocess.Popen(
                ["zstd", "-q", "-dc", str(self._path)],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
            )
            assert self._proc.stdout is not None
            self._text = io.TextIOWrapper(self._proc.stdout, encoding="utf-8")
            yield from self._text
            return

        try:
            import zstandard as zstd
        except ImportError as e:
            raise RuntimeError(
                "need `zstd` in PATH or `pip install zstandard` to read .jsonl.zst"
            ) from e

        raw = self._path.open("rb")
        dec = zstd.ZstdDecompressor().stream_reader(raw)
        self._text = io.TextIOWrapper(dec, encoding="utf-8")
        self._zstd_fallback = (raw, dec)
        yield from self._text

    def close(self) -> None:
        if self._text is not None:
            try:
                self._text.close()
            except OSError:
                pass
            self._text = None
        if self._proc is not None:
            if self._proc.poll() is None:
                self._proc.kill()
                self._proc.wait()
            self._proc = None
        if self._zstd_fallback is not None:
            raw, dec = self._zstd_fallback
            dec.close()
            raw.close()
            self._zstd_fallback = None


def pm_from_lookup(lookup_path: str | Path, simulation_id: int) -> int | None:
    lookup_path = Path(lookup_path)
    if not lookup_path.is_file():
        return None
    with lookup_path.open(newline="", encoding="utf-8") as f:
        for row in csv.reader(f):
            if len(row) < 3:
                continue
            try:
                if int(row[0]) == simulation_id:
                    return int(row[2])
            except ValueError:
                continue
    return None


def find_scenario(path: str | Path, simulation_id: int) -> tuple[int, dict[str, Any]]:
    path = Path(path)
    reader = ZstLineReader(path)
    try:
        for line_no, line in enumerate(reader, 1):
            line = line.strip()
            if not line:
                continue
            try:
                rec = json.loads(line)
            except json.JSONDecodeError as e:
                raise ValueError(f"{path}:{line_no}: invalid JSON: {e}") from e
            if rec.get("id") == simulation_id:
                return line_no, rec
    finally:
        reader.close()
    raise LookupError(f"simulation id {simulation_id} not found in {path}")
