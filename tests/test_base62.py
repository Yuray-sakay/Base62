import pytest

from main import base62_decode, base62_encode


VECTORS = [
    (0, "0"), (1, "1"), (9, "9"), (10, "a"), (35, "z"),
    (36, "A"), (61, "Z"), (62, "10"), (63, "11"),
    (3843, "ZZ"), (3844, "100"),
]


@pytest.mark.parametrize(("number", "code"), VECTORS)
def test_known_encodings(number, code):
    assert base62_encode(number) == code


@pytest.mark.parametrize(("number", "code"), VECTORS)
def test_known_decodings(number, code):
    assert base62_decode(code) == number


@pytest.mark.parametrize("number", [0, 62**3 - 1, 62**3, 2**63 - 1, 10**100])
def test_round_trip(number):
    assert base62_decode(base62_encode(number)) == number


@pytest.mark.parametrize("number", [-1, -62])
def test_encode_rejects_negative_numbers(number):
    with pytest.raises(ValueError):
        base62_encode(number)


@pytest.mark.parametrize("code", ["", " ", " 1", "1\n", "-1", "1!", "a/b", "é", "１"])
def test_decode_rejects_invalid_codes(code):
    with pytest.raises(ValueError):
        base62_decode(code)
