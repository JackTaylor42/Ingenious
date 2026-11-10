"""Calculate salted password hashes without changing submitted characters."""

import hashlib
import hmac
import secrets


def hash_password(password):
    salt = secrets.token_bytes(16)
    result = hashlib.scrypt(password.encode('utf-8'), salt=salt,
                            n=131072, r=8, p=1, dklen=64, maxmem=268435456)
    return f'scrypt$131072$8$1${salt.hex()}${result.hex()}'


def verify_password(password, password_hash):
    algorithm, cost, block_size, parallelism, salt, expected = password_hash.split('$')
    result = hashlib.scrypt(password.encode('utf-8'), salt=bytes.fromhex(salt),
                            n=int(cost), r=int(block_size), p=int(parallelism),
                            dklen=64, maxmem=268435456)
    return hmac.compare_digest(result, bytes.fromhex(expected))
