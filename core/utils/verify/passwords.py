"""Calculate salted password hashes without changing submitted characters."""

import hashlib
import hmac
import secrets


def hash_password(password):
    """User scrypt to hash a password with salt."""
    salt = secrets.token_bytes(16)
    result = hashlib.scrypt(password.encode('utf-8'), salt=salt,
                            n=131072, r=8, p=1, dklen=64, maxmem=268435456)
    return f'scrypt$131072$8$1${salt.hex()}${result.hex()}'


def verify_password(password, password_hash):
    """Verify a password against the stored hash."""
    # extract hash and salt from stored data.
    algorithm, cost, block_size, parallelism, salt, expected = password_hash.split('$')
    # hash password to be verified.
    result = hashlib.scrypt(password.encode('utf-8'), salt=bytes.fromhex(salt),
                            n=int(cost), r=int(block_size), p=int(parallelism),
                            dklen=64, maxmem=268435456)
    # compare all digits to prevent timing attack.
    return hmac.compare_digest(result, bytes.fromhex(expected))
