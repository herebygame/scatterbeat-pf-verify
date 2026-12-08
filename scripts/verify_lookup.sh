#!/usr/bin/env bash
# Thin wrapper around scatterbeat_pf_verify lookup.
set -euo pipefail

usage() {
  cat <<'EOF'
Usage: verify_lookup.sh --table PATH --rand RAND --expected-id ID [--expected-sha256 HASH]

Example:
  ./scripts/verify_lookup.sh \
    --table ./lookUpTable_base_0.csv \
    --rand 779448870630308 \
    --expected-id 190084 \
    --expected-sha256 2955951aa50a03943aa4f255235abb5289a54bf5ea310553d74938162bf515ef
EOF
}

TABLE=""
RAND=""
EXPECTED_ID=""
EXPECTED_SHA256=""

while [[ $# -gt 0 ]]; do
  case "$1" in
    --table) TABLE="$2"; shift 2 ;;
    --rand) RAND="$2"; shift 2 ;;
    --expected-id) EXPECTED_ID="$2"; shift 2 ;;
    --expected-sha256) EXPECTED_SHA256="$2"; shift 2 ;;
    -h|--help) usage; exit 0 ;;
    *) echo "unknown argument: $1" >&2; usage; exit 2 ;;
  esac
done

if [[ -z "$TABLE" || -z "$RAND" || -z "$EXPECTED_ID" ]]; then
  usage >&2
  exit 2
fi

args=(lookup --table "$TABLE" --rand "$RAND" --expected-id "$EXPECTED_ID")
if [[ -n "$EXPECTED_SHA256" ]]; then
  args+=(--expected-sha256 "$EXPECTED_SHA256")
fi

exec python3 -m scatterbeat_pf_verify "${args[@]}"
