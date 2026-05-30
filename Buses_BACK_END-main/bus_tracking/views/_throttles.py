# bus_tracking/views/_throttles.py
"""
Custom DRF throttle classes for the bus tracking API.
"""

from rest_framework.throttling import UserRateThrottle, AnonRateThrottle


class DriverLocationThrottle(UserRateThrottle):
    """
    Strict throttle for the driver location-upload endpoint.
    The Driver App sends GPS every 30 seconds, so 120/min is very generous
    (4× headroom) while still blocking runaway loops or buggy clients.
    Scope name must be listed in settings.DEFAULT_THROTTLE_RATES.
    """
    scope = 'driver_location'


class PublicReadThrottle(AnonRateThrottle):
    """
    Throttle for public (unauthenticated) read-only endpoints such as
    bus stop and route listings consumed by the passenger app.
    """
    scope = 'public_read'
