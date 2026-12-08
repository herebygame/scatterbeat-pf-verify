from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from scatterbeat_pf_verify import __version__
from scatterbeat_pf_verify.books import find_scenario, pm_from_lookup
from scatterbeat_pf_verify.hash import HashMismatchError, sha256_file, verify_sha256
from scatterbeat_pf_verify.lookup import lookup_rand, parse_int


def _cmd_hash(args: argparse.Namespace) -> int:
    path = Path(args.file)
    if not path.is_file():
        print(f"error: file not found: {path}", file=sys.stderr)
        return 2
    actual = sha256_file(path)
    if args.quiet:
        print(actual)
    else:
        print(f"file:   {path}")
        print(f"sha256: {actual}")
    if args.expected_sha256:
        try:
            verify_sha256(path, args.expected_sha256)
        except HashMismatchError as e:
            print(f"FAIL: {e}", file=sys.stderr)
            return 1
        if not args.quiet:
            print("sha256: OK")
    return 0


def _cmd_lookup(args: argparse.Namespace) -> int:
    table = Path(args.table)
    if not table.is_file():
        print(f"error: lookup table not found: {table}", file=sys.stderr)
        return 2

    if args.expected_sha256:
        try:
            verify_sha256(table, args.expected_sha256)
        except HashMismatchError as e:
            print(f"FAIL: {e}", file=sys.stderr)
            return 1
        if not args.quiet:
            print(f"lookup sha256: OK")

    try:
        rand = parse_int(args.rand, label="rand")
        result = lookup_rand(table, rand)
    except (ValueError, RuntimeError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 2

    if args.expected_id is not None and args.expected_id != result.simulation_id:
        print(
            f"FAIL: expected simulationId={args.expected_id}, got {result.simulation_id}",
            file=sys.stderr,
        )
        return 1

    if args.quiet:
        print(result.simulation_id)
    else:
        print(f"table:          {table}")
        print(f"rand:           {rand}")
        print(f"simulationId:   {result.simulation_id}")
        print(f"payoutMult:     {result.payout_multiplier}")
        print(f"totalWeight W:  {result.total_weight}")
        if args.expected_id is not None:
            print("simulationId:   OK")

    return 0


def _cmd_books(args: argparse.Namespace) -> int:
    books = Path(args.books)
    if not books.is_file():
        print(f"error: books file not found: {books}", file=sys.stderr)
        return 2

    if args.expected_sha256:
        try:
            verify_sha256(books, args.expected_sha256)
        except HashMismatchError as e:
            print(f"FAIL: {e}", file=sys.stderr)
            return 1
        if not args.quiet:
            print(f"books sha256: OK")

    try:
        line_no, rec = find_scenario(books, args.id)
    except LookupError as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    except (ValueError, RuntimeError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 2

    events = rec.get("events")
    if events is None:
        print(f"error: {books}:{line_no}: row has no 'events' field", file=sys.stderr)
        return 2

    pm_lookup = pm_from_lookup(args.lookup, args.id) if args.lookup else None
    pm_books = rec.get("payoutMultiplier")

    if args.expected_pm is not None:
        ref = pm_lookup if pm_lookup is not None else pm_books
        if ref is None:
            print(
                "error: --expected-pm set but payoutMultiplier not found in books or lookup",
                file=sys.stderr,
            )
            return 2
        if ref != args.expected_pm:
            print(
                f"FAIL: expected payoutMultiplier={args.expected_pm}, got {ref}",
                file=sys.stderr,
            )
            return 1

    if args.quiet:
        print(json.dumps(events, ensure_ascii=False))
        return 0
    if args.json:
        print(json.dumps(rec, ensure_ascii=False, indent=2))
        return 0

    print(f"books:          {books}")
    print(f"line:           {line_no}")
    print(f"simulationId:   {args.id}")
    if pm_books is not None:
        print(f"payoutMult:     {pm_books}  (from books)")
    if pm_lookup is not None:
        print(f"payoutMult:     {pm_lookup}  (from lookUpTable)")
    if isinstance(events, list):
        print(f"events:         {len(events)} item(s)")
    else:
        print(f"events:         {type(events).__name__}")
    return 0


def _verify_lookup_section(
    table: Path,
    *,
    rand: str,
    lookup_sha256: str | None,
    expected_id: int | None,
    quiet: bool,
) -> tuple[int, int | None, int | None]:
    """Step 3: rand → simulationId. Returns (exit_code, simulation_id, pm_lookup)."""
    if not table.is_file():
        print(f"error: lookup table not found: {table}", file=sys.stderr)
        return 2, None, None

    if not quiet:
        print("=== lookup (simulationId) ===")

    if lookup_sha256:
        try:
            verify_sha256(table, lookup_sha256)
        except HashMismatchError as e:
            print(f"FAIL: {e}", file=sys.stderr)
            return 1, None, None
        if not quiet:
            print("lookup sha256: OK")

    try:
        rand_int = parse_int(rand, label="rand")
        lookup_result = lookup_rand(table, rand_int)
    except (ValueError, RuntimeError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 2, None, None

    simulation_id = lookup_result.simulation_id
    if expected_id is not None and expected_id != simulation_id:
        print(
            f"FAIL: expected simulationId={expected_id}, got {simulation_id}",
            file=sys.stderr,
        )
        return 1, None, None

    if not quiet:
        print(f"rand:           {rand_int}")
        print(f"simulationId:   {simulation_id}")
        print(f"payoutMult:     {lookup_result.payout_multiplier}  (from lookUpTable)")
        print(f"totalWeight W:  {lookup_result.total_weight}")
        if expected_id is not None:
            print("simulationId:   OK")
    elif expected_id is not None:
        print(simulation_id)

    return 0, simulation_id, lookup_result.payout_multiplier


def _verify_books_section(
    books: Path,
    simulation_id: int,
    *,
    books_sha256: str | None,
    pm_lookup: int | None,
    expected_pm: int | None,
    quiet: bool,
    json_out: bool,
) -> int:
    """Step 4: find scenario in books. Returns exit_code."""
    if not books.is_file():
        print(f"error: books file not found: {books}", file=sys.stderr)
        return 2

    if not quiet and not json_out:
        print("=== books ===")

    if books_sha256:
        try:
            verify_sha256(books, books_sha256)
        except HashMismatchError as e:
            print(f"FAIL: {e}", file=sys.stderr)
            return 1
        if not quiet and not json_out:
            print("books sha256: OK")

    try:
        line_no, rec = find_scenario(books, simulation_id)
    except LookupError as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    except (ValueError, RuntimeError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 2

    events = rec.get("events")
    if events is None:
        print(f"error: {books}:{line_no}: row has no 'events' field", file=sys.stderr)
        return 2

    pm_books = rec.get("payoutMultiplier")

    if pm_lookup is not None and pm_books is not None and pm_books != pm_lookup:
        print(
            f"FAIL: payoutMultiplier mismatch — lookUpTable={pm_lookup}, books={pm_books}",
            file=sys.stderr,
        )
        return 1

    if expected_pm is not None:
        ref = pm_books if pm_books is not None else pm_lookup
        if ref is None:
            print(
                "error: --expected-pm set but payoutMultiplier not found in books or lookup",
                file=sys.stderr,
            )
            return 2
        if ref != expected_pm:
            print(
                f"FAIL: expected payoutMultiplier={expected_pm}, got {ref}",
                file=sys.stderr,
            )
            return 1

    if json_out:
        print(json.dumps(rec, ensure_ascii=False, indent=2))
        return 0

    if not quiet:
        print(f"simulationId:   {simulation_id}")
        if pm_books is not None:
            print(f"payoutMult:     {pm_books}  (from books)")
        if isinstance(events, list):
            print(f"events:         {len(events)} item(s)")
        else:
            print(f"events:         {type(events).__name__}")
        if expected_pm is not None:
            print("payoutMult:     OK")

    return 0


def _cmd_verify(args: argparse.Namespace) -> int:
    """One command: lookup only, books only, or both (full verification)."""
    has_table = args.table is not None
    has_books = args.books is not None

    if not has_table and not has_books:
        print("error: pass --table and/or --books", file=sys.stderr)
        return 2

    if has_table and not args.rand:
        print("error: --rand is required with --table", file=sys.stderr)
        return 2

    if has_books and not has_table and args.expected_id is None:
        print("error: --expected-id is required with --books alone", file=sys.stderr)
        return 2

    pm_lookup: int | None = None
    simulation_id: int | None = args.expected_id

    if has_table:
        assert args.rand is not None
        code, lookup_sid, pm_lookup = _verify_lookup_section(
            Path(args.table),
            rand=args.rand,
            lookup_sha256=args.lookup_sha256,
            expected_id=args.expected_id,
            quiet=args.quiet and not has_books,
        )
        if code != 0:
            return code
        simulation_id = lookup_sid

    if not has_books:
        if not args.quiet:
            print("\nAll checks passed.")
        return 0

    assert simulation_id is not None
    if has_table and not args.quiet:
        print()

    code = _verify_books_section(
        Path(args.books),
        simulation_id,
        books_sha256=args.books_sha256,
        pm_lookup=pm_lookup,
        expected_pm=args.expected_pm,
        quiet=args.quiet,
        json_out=args.json,
    )
    if code != 0:
        return code

    if not args.quiet and not args.json:
        label = "Full verification passed." if has_table else "Books verification passed."
        print(f"\n{label}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="scatterbeat-pf-verify",
        description="Verify Scatterbeat provably fair math files locally.",
    )
    p.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    sub = p.add_subparsers(dest="command", required=True)

    hash_p = sub.add_parser("hash", help="Print SHA-256 of a file (optional compare)")
    hash_p.add_argument("file", help="Path to file")
    hash_p.add_argument(
        "--expected-sha256",
        help="Expected lowercase hex SHA-256 (exit 1 on mismatch)",
    )
    hash_p.add_argument("-q", "--quiet", action="store_true", help="Print only the hash")
    hash_p.set_defaults(func=_cmd_hash)

    lookup_p = sub.add_parser(
        "lookup",
        help="Map rand to simulationId using lookUpTable CSV (provably fair step 3)",
    )
    lookup_p.add_argument(
        "--table",
        "-t",
        required=True,
        help="Path to lookUpTable_<mode>_0.csv",
    )
    lookup_p.add_argument(
        "--rand",
        "-r",
        required=True,
        help="rand from step 2 (decimal integer)",
    )
    lookup_p.add_argument(
        "--expected-id",
        type=int,
        help="simulationId from bet card / calculator (exit 1 on mismatch)",
    )
    lookup_p.add_argument(
        "--expected-sha256",
        help="Expected sha256 of the lookup CSV from L2 commitments",
    )
    lookup_p.add_argument("-q", "--quiet", action="store_true", help="Print only simulationId")
    lookup_p.set_defaults(func=_cmd_lookup)

    books_p = sub.add_parser(
        "books",
        help="Find scenario events in books_*.jsonl.zst by simulationId (optional step 4)",
    )
    books_p.add_argument(
        "--books",
        "-b",
        required=True,
        help="Path to books_<mode>.jsonl.zst",
    )
    books_p.add_argument(
        "--id",
        "-i",
        type=int,
        required=True,
        help="simulationId",
    )
    books_p.add_argument(
        "--lookup",
        help="Optional lookUpTable CSV to cross-check payoutMultiplier",
    )
    books_p.add_argument(
        "--expected-pm",
        type=int,
        help="Expected payoutMultiplier from bet card",
    )
    books_p.add_argument(
        "--expected-sha256",
        help="Expected sha256 of the compressed books file from L2 commitments",
    )
    books_p.add_argument("--json", action="store_true", help="Print full books row as JSON")
    books_p.add_argument("-q", "--quiet", action="store_true", help="Print only events JSON")
    books_p.set_defaults(func=_cmd_books)

    verify_p = sub.add_parser(
        "verify",
        help="One command: --table only (step 3), --books only (step 4), or both (full)",
    )
    verify_p.add_argument(
        "--table",
        "-t",
        help="Path to lookUpTable CSV (with --rand → simulationId check)",
    )
    verify_p.add_argument(
        "--rand",
        "-r",
        help="rand from L2 step 2 (required with --table)",
    )
    verify_p.add_argument(
        "--expected-id",
        "-i",
        type=int,
        help="simulationId from bet card (required with --books alone; optional cross-check with --table)",
    )
    verify_p.add_argument(
        "--lookup-sha256",
        help="Expected sha256 of the lookup CSV from L2 commitments",
    )
    verify_p.add_argument(
        "--books",
        "-b",
        help="Path to books_<mode>.jsonl.zst (books-only or full verification)",
    )
    verify_p.add_argument(
        "--books-sha256",
        help="Expected sha256 of the compressed books file from L2 commitments",
    )
    verify_p.add_argument(
        "--expected-pm",
        type=int,
        help="Expected payoutMultiplier from bet card verification block",
    )
    verify_p.add_argument("-q", "--quiet", action="store_true", help="Minimal output")
    verify_p.add_argument(
        "--json",
        action="store_true",
        help="With --books: print full books row as JSON",
    )
    verify_p.set_defaults(func=_cmd_verify)

    return p


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
