import pytest
from fastapi import HTTPException

from utils.zoom.zoom import validate_zoom_number

pytestmark = pytest.mark.zoom(9)


@pytest.mark.parametrize('number', [1, 2**31, 89437217536, 10**11 - 1])
def test_validate_zoom_number_accepts_positive_values_through_eleven_digits(number):
    assert validate_zoom_number(number) == number


@pytest.mark.parametrize('number', [None, False, True, 0, -1, 10**11, 10**11 + 1, 2**63,
                                  1.0, '89437217536', '', [], {}])
def test_validate_zoom_number_rejects_invalid_types_and_range(number):
    with pytest.raises(HTTPException) as error:
        validate_zoom_number(number)
    assert error.value.status_code == 422
    assert error.value.detail == 'zoom_number must be a positive integer with at most 11 digits.'
