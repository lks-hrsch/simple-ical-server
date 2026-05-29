"""Utilities for address formatting and geocoding via the Nominatim service.

Geocoding results are cached in-process using :func:`functools.lru_cache`
so that repeated lookups for the same address (common when many events
share a venue) do not generate redundant HTTP requests to Nominatim.

Live (cache-miss) lookups are additionally throttled to at most one per
second by :data:`_geocode_limiter` to comply with Nominatim's usage policy.

Note:
    Nominatim's usage policy requires a meaningful ``User-Agent`` string
    and prohibits more than one request per second.  The ``user_agent``
    value is taken from :data:`src.settings.settings` so it can be
    configured via the ``USER_AGENT`` environment variable.
"""

import re
import threading
import time
from functools import lru_cache

from geopy.geocoders import Nominatim

from src.settings import settings


class _RateLimiter:
    """Enforce a minimum interval between successive ``wait()`` calls.

    Thread-safe: FastAPI serves sync routes from a threadpool, so several
    requests may geocode at once.  The lock guarantees the one-request-per-
    second invariant holds across all of them.  Blocking with
    ``time.sleep`` is fine here because it runs in a worker thread, not on
    the event loop.
    """

    def __init__(self, min_interval: float) -> None:
        self._min_interval = min_interval
        self._lock = threading.Lock()
        self._last = 0.0

    def wait(self) -> None:
        with self._lock:
            remaining = self._min_interval - (time.monotonic() - self._last)
            if remaining > 0:
                time.sleep(remaining)
            self._last = time.monotonic()


# Nominatim allows at most one request per second.
_geocode_limiter = _RateLimiter(1.0)


@lru_cache(maxsize=128)
def get_coordinates(address: str) -> tuple[float, float] | None:
    """Return the latitude and longitude for an address string.

    Results are memoised with an LRU cache keyed on the exact address
    string, so identical addresses are only geocoded once per process
    lifetime.  Geocoding can be disabled globally by setting
    ``GEOCODE_ENABLED=false`` in the environment.

    Live (cache-miss) lookups are throttled to one request per second via
    :data:`_geocode_limiter`.  Cached and disabled lookups return without
    waiting, since they never reach the network.

    Args:
        address: A full address string to geocode, e.g.
            ``"Musterstraße 1, 12345 Berlin, Germany"``.

    Returns:
        A ``(latitude, longitude)`` tuple of floats when the address is
        successfully resolved, or ``None`` if geocoding is disabled, the
        address could not be found, or any network/API error occurs.
    """
    if not settings.geocode_enabled:
        return None

    _geocode_limiter.wait()
    geocoder = Nominatim(user_agent=settings.user_agent)
    try:
        location = geocoder.geocode(address)
        if location:
            return (location.latitude, location.longitude)
    except Exception:
        # Silently swallow geocoding errors so a single bad address does
        # not abort the entire calendar generation.
        pass
    return None


def format_address(address: str, place: str = "") -> str:
    """Format a raw address string for consistent display and geocoding.

    Applies two transformations:

    1. **ZIP-code comma insertion** — If the address contains no comma
       and matches the pattern ``<street> <5-digit-zip> <city>``, a
       comma is inserted before the ZIP code so the result looks like
       ``"Musterstraße 1, 12345 Berlin"``.
    2. **Place appending** — If a non-empty ``place`` string is given
       (e.g. ``"Germany"``), it is appended after a comma.

    Args:
        address: Raw street/location string from the CSV.  May be empty.
        place: Optional country or region suffix (e.g. ``"Germany"``).
            Defaults to an empty string.

    Returns:
        A formatted address string.  When ``address`` is empty and
        ``place`` is provided, only the ``place`` value is returned.
        When both are empty, an empty string is returned.

    Examples:
        >>> format_address("Musterstraße 1 12345 Berlin", "Germany")
        'Musterstraße 1, 12345 Berlin, Germany'
        >>> format_address("Musterstraße 1, 12345 Berlin")
        'Musterstraße 1, 12345 Berlin'
        >>> format_address("", "Germany")
        'Germany'
    """
    # Heuristic: Insert comma before 5-digit ZIP code if missing.
    # This handles German addresses written without punctuation in the CSV.
    if address and "," not in address:
        address = re.sub(r"^(.*?)\s+(\d{5})\s+(.*)$", r"\1, \2 \3", address)

    if address and place:
        return f"{address}, {place}"
    return address or place
