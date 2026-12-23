"""Base62 for nonnegative integers and UTF-8 text (one 0 per leading null byte)."""

import argparse

ALPHABET = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz"
VALUES = {char: i for i, char in enumerate(ALPHABET)}


def encode(number: int) -> str:
    if not isinstance(number, int):
        raise TypeError("expected an integer")
    if number < 0:
        raise ValueError("expected a nonnegative integer")
    digits = []
    while number:
        number, remainder = divmod(number, 62)
        digits.append(ALPHABET[remainder])
    return "".join(reversed(digits)) or "0"


def decode(value: str) -> int:
    if not isinstance(value, str):
        raise TypeError("expected a string")
    if not value:
        raise ValueError("empty Base62 number")
    number = 0
    for char in value:
        if char not in VALUES:
            raise ValueError(f"invalid Base62 character: {char!r}")
        number = number * 62 + VALUES[char]
    return number


def encode_bytes(data: bytes) -> str:
    payload = data.lstrip(b"\0")
    prefix = "0" * (len(data) - len(payload))
    return prefix + (encode(int.from_bytes(payload)) if payload else "")


def decode_bytes(value: str) -> bytes:
    payload = value.lstrip("0")
    prefix = b"\0" * (len(value) - len(payload))
    number = decode(payload) if payload else 0
    return prefix + number.to_bytes((number.bit_length() + 7) // 8)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("operation", choices=("encode", "decode"))
    parser.add_argument("value")
    parser.add_argument("--text", action="store_true", help="use UTF-8 instead of integers")
    args = parser.parse_args()
    try:
        if args.operation == "encode":
            print(encode_bytes(args.value.encode()) if args.text else encode(int(args.value)))
        else:
            print(decode_bytes(args.value).decode() if args.text else decode(args.value))
    except ValueError as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
