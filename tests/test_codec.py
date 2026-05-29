"""Unit tests for the base62 codec."""

from __future__ import annotations

import pytest

from url_shortener import codec


def test_encode_decode_roundtrip():
    for n in [0, 1, 61, 62, 12345, 100_000, 9_999_999]:
        assert codec.decode(codec.encode(n)) == n


def test_encode_zero_is_first_char():
    assert codec.encode(0) == "0"


def test_encode_uses_base62():
    assert codec.encode(61) == "Z"
    assert codec.encode(62) == "10"


def test_code_for_id_applies_offset_and_is_unique():
    c1 = codec.code_for_id(1)
    c2 = codec.code_for_id(2)
    assert c1 != c2
    assert len(c1) >= 2  # offset keeps codes from being a single char


def test_decode_rejects_invalid_char():
    with pytest.raises(ValueError):
        codec.decode("abc!")
