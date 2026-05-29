"""Base62 encoding for turning a numeric id into a short, URL-safe code.

Each link's auto-increment id is offset and base62-encoded, which guarantees a
unique, compact code without any collision checking. An offset keeps the very
first codes from being a single character.
"""

from __future__ import annotations

ALPHABET = "0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ"
BASE = len(ALPHABET)

# Offset so id=1 doesn't produce a 1-character code; ~"q0u" length codes start.
OFFSET = 100_000


def encode(number: int) -> str:
    """Encode a non-negative integer as a base62 string."""
    if number < 0:
        raise ValueError("Cannot encode a negative number.")
    if number == 0:
        return ALPHABET[0]
    digits = []
    while number:
        number, rem = divmod(number, BASE)
        digits.append(ALPHABET[rem])
    return "".join(reversed(digits))


def decode(code: str) -> int:
    """Decode a base62 string back into an integer."""
    number = 0
    for char in code:
        index = ALPHABET.find(char)
        if index < 0:
            raise ValueError(f"Invalid base62 character: {char!r}")
        number = number * BASE + index
    return number


def code_for_id(link_id: int) -> str:
    """Produce the short code for a given link id."""
    return encode(link_id + OFFSET)
