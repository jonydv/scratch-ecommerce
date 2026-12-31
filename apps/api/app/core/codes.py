"""Short codes that a person can read aloud."""

import secrets

# Without letters that look alike. Random, so it does not tell how many there are.
ALPHABET = "23456789ABCDEFGHJKMNPQRSTVWXYZ"
LENGTH = 8


def random_code() -> str:
    return "".join(secrets.choice(ALPHABET) for _ in range(LENGTH))
