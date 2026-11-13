import hashlib
import secrets
from unittest.mock import Mock

from session_support import function, load


def test_hash_format_salt_and_independent_utf8_verification():
    module = load('utils.common.credential')
    hashing = function(module, 'hash_password')
    checking = function(module, 'verify_password')
    password = secrets.token_hex(5) + 'É界'
    first, second = hashing(password), hashing(password)
    assert first != second
    for encoded in (first, second):
        algorithm, cost, block_size, parallelism, salt, expected = encoded.split('$')
        assert (algorithm, cost, block_size, parallelism) == ('scrypt', '131072', '8', '1')
        assert len(salt) == 32 and len(expected) == 128
        assert salt == bytes.fromhex(salt).hex() and expected == bytes.fromhex(expected).hex()
        actual = hashlib.scrypt(password.encode('utf-8'), salt=bytes.fromhex(salt),
                                n=131072, r=8, p=1, dklen=64, maxmem=268435456)
        assert actual.hex() == expected
        assert checking(password, encoded) is True
        assert checking(password.swapcase(), encoded) is False
        assert checking(secrets.token_hex(8), encoded) is False
    assert password not in first and password not in second


def test_hash_and_verify_use_exact_work_settings_and_constant_time_comparison(monkeypatch):
    module = load('utils.common.credential')
    hashing = function(module, 'hash_password')
    checking = function(module, 'verify_password')
    password, salt, result = secrets.token_hex(8), secrets.token_bytes(16), secrets.token_bytes(64)
    monkeypatch.setattr(module.secrets, 'token_bytes', Mock(return_value=salt))
    calculation = Mock(return_value=result)
    monkeypatch.setattr(module.hashlib, 'scrypt', calculation)
    comparison = Mock(return_value=True)
    monkeypatch.setattr(module.hmac, 'compare_digest', comparison)
    encoded = hashing(password)
    assert encoded == f'scrypt$131072$8$1${salt.hex()}${result.hex()}'
    module.secrets.token_bytes.assert_called_once_with(16)
    assert checking(password, encoded) is True
    assert calculation.call_count == 2
    for call in calculation.call_args_list:
        assert call.args == (password.encode('utf-8'),)
        assert call.kwargs == dict(salt=salt, n=131072, r=8, p=1, dklen=64, maxmem=268435456)
    comparison.assert_called_once()
    assert comparison.call_args.args in ((result, result), (result.hex(), result.hex()))
