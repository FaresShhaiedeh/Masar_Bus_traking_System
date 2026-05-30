# bus_tracking/views/__init__.py
"""
Public API surface for bus_tracking.views.

All view classes and functions are re-exported here so that
bus_tracking/urls.py can continue to use:
    from . import views
    views.SomeName
    from .views import SomeName, ...

without any changes.
"""

# ── Helpers (also exposed for tests that import directly from views) ──────────
from ._helpers import (
    is_truthy as _is_truthy,          # keep old underscore name for compat
    parse_limit as _parse_limit,
    build_cache_key as _build_cache_key,
    invalidate_bus_cache as _invalidate_bus_cache,
    invalidate_busline_cache as _invalidate_busline_cache,
    invalidate_driver_cache as _invalidate_driver_cache,
    ordered_stops_for_line as _ordered_stops_for_line,  # used by tests
    haversine,
)

# Public aliases without leading underscore (used by some tests)
from ._helpers import is_truthy, parse_limit, ordered_stops_for_line

# ── ViewSets ──────────────────────────────────────────────────────────────────
from .buses import BusViewSet, BusLocationLogViewSet
from .lines import BusLineViewSet
from .stops import BusStopViewSet, bus_line_stop_detail_view
from .drivers import DriverViewSet, DriverAuthView
from .alerts import AlertViewSet
from .complaints import ComplaintViewSet, submit_complaint

# ── Standalone views that live in the original views.py namespace ─────────────
from ..serializers import LocationSerializer
from rest_framework import viewsets as _viewsets
from ..models import Location as _Location


class LocationViewSet(_viewsets.ModelViewSet):
    """Simple CRUD viewset for Location objects."""
    queryset = _Location.objects.all()
    serializer_class = LocationSerializer

# ── Analytics / Reports ───────────────────────────────────────────────────────
from .reports import (
    fleet_performance,
    bus_distance_report,
    stop_frequency_report,
    dashboard_metrics,
)

# ── n8n / External Integrations ───────────────────────────────────────────────
from .integrations import (
    n8n_predictions_webhook,
    send_driver_notification,
    emergency_dispatch,
    apply_daily_allocations,
)

__all__ = [
    # Helpers
    '_is_truthy', '_parse_limit', '_build_cache_key',
    '_invalidate_bus_cache', '_invalidate_busline_cache', '_invalidate_driver_cache',
    '_ordered_stops_for_line',
    'is_truthy', 'parse_limit', 'ordered_stops_for_line', 'haversine',
    # ViewSets
    'LocationViewSet',
    'BusViewSet', 'BusLocationLogViewSet',
    'BusLineViewSet',
    'BusStopViewSet', 'bus_line_stop_detail_view',
    'DriverViewSet', 'DriverAuthView',
    'AlertViewSet',
    'ComplaintViewSet', 'submit_complaint',
    # Reports
    'fleet_performance', 'bus_distance_report', 'stop_frequency_report', 'dashboard_metrics',
    # Integrations
    'n8n_predictions_webhook', 'send_driver_notification', 'emergency_dispatch', 'apply_daily_allocations',
]
