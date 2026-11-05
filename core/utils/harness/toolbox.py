# Tool failures use controlled diagnostics; native dispatch owns their propagation.
import logging
import math
import httpx
from langchain_core.tools import tool  # Native schema generation exposes only coordinates.

logger = logging.getLogger(__name__)


# Tool-local ownership keeps requests and cancellation inside the agent invocation.
@tool('getWeather')
async def get_weather(lat: float, lon: float) -> float:
    """Return the current temperature in Celsius at latitude lat and longitude lon."""
    try:
        # Invalid coordinates must fail before opening an HTTP client.
        if not math.isfinite(lat) or not math.isfinite(lon) or not -90 <= lat <= 90 or not -180 <= lon <= 180:
            raise ValueError('Coordinates must be finite and within geographic bounds.')
        async with httpx.AsyncClient(timeout=None) as client:
            # The agent's total budget governs this single, unretried HTTP attempt.
            response = await client.get('https://api.open-meteo.com/v1/forecast', params={
                'latitude': lat, 'longitude': lon,
                'current': 'temperature_2m', 'temperature_unit': 'celsius',
            })
            # Failed HTTP or malformed data cannot become successful tool content.
            response.raise_for_status()
            temperature = response.json()['current']['temperature_2m']
            if temperature is None:
                raise ValueError('Current temperature is unavailable.')
            return temperature  # Preserve the observed Celsius value.
    except Exception as error:
        status = getattr(getattr(error, 'response', None), 'status_code', None)
        # Logs contain neither provider text nor weather response payloads.
        metadata = dict(operation='weather_request', error_type=type(error).__name__)
        if type(status) is int:
            metadata['status_code'] = status
        logger.error('Weather request failed', extra=metadata)  # No traceback text.
        raise
