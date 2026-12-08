from pathlib import Path

import pytest

from scatterbeat_pf_verify.hash import HashMismatchError, sha256_file, verify_sha256
from scatterbeat_pf_verify.lookup import id_at_rand, load_lookup, lookup_rand

FIXTURE = Path(__file__).parent / "fixtures" / "sample_lookup.csv"


def test_load_lookup_prefix():
    ids, prefix, pms = load_lookup(FIXTURE)
    assert ids == [100, 200, 300]
    assert prefix == [10, 40, 100]
    assert pms == [500, 1000, 2000]


@pytest.mark.parametrize(
    ("rand", "sid", "pm", "row"),
    [
        (0, 100, 500, 0),
        (9, 100, 500, 0),
        (10, 200, 1000, 1),
        (39, 200, 1000, 1),
        (40, 300, 2000, 2),
        (99, 300, 2000, 2),
    ],
)
def test_id_at_rand(rand: int, sid: int, pm: int, row: int):
    ids, prefix, pms = load_lookup(FIXTURE)
    result = id_at_rand(ids, prefix, pms, rand)
    assert result.simulation_id == sid
    assert result.payout_multiplier == pm
    assert result.row == row
    assert result.total_weight == 100


def test_rand_out_of_range():
    with pytest.raises(ValueError, match="out of range"):
        lookup_rand(FIXTURE, 100)


def test_sha256_fixture():
    digest = sha256_file(FIXTURE)
    verify_sha256(FIXTURE, digest)
    with pytest.raises(HashMismatchError):
        verify_sha256(FIXTURE, "0" * 64)
