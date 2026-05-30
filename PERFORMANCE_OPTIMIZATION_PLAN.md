# Implementation Plan - Backend Performance Optimization

This plan outlines the implementation of performance optimizations on the Django backend to reduce database query overhead and write/cache thrashing during high-frequency bus location updates.

---

## User Review Required

We are proposing three targeted optimizations to the Django backend to make it run faster and scale better:

> [!NOTE]
> **1. Route Stops Caching**
> - **Problem**: The helper function `_ordered_stops_for_line` queries the database for route stops on every single location update, ETA request, and off-route calculation. This is a static query returning the same stops every time.
> - **Solution**: Cache the results of this query in Django's caching framework (`locmem` or `redis`) for up to 1 hour. We will use a versioned cache key (`bus_line_stops:v{version}:{route_id}`) tied to the `'bus-lines'` cache namespace. When routes/stops change, the version is bumped, immediately invalidating the cache safely.

> [!NOTE]
> **2. Eliminate Query Duplication in `update_location`**
> - **Problem**: Within a single telemetry post request to `update_location`, `_ordered_stops_for_line` is called up to **three separate times** (once for snapping, once for ETA broadcasting, and once for off-route checks).
> - **Solution**: Fetch the list of stops once at the beginning of the `update_location` request, store it in a local variable, and reuse it throughout the snapping, broadcast, and off-route checking logic. This eliminates two DB queries per GPS tick even when cache is missed.

> [!WARNING]
> **3. Prevent Cache Thrashing on Telemetry Writes**
> - **Problem**: Every time a bus updates its location (usually every 10–30s per bus), the code calls `_invalidate_bus_cache()` and `_invalidate_driver_cache()`. This bumps the cache versions for all buses and drivers, which completely invalidates the cache for listing endpoints like `/api/buses/` and `/api/buses/active/`. Under a fleet of active buses, the cache version increments multiple times per second, rendering the HTTP list API cache 100% useless and forcing database reads on every single HTTP API call.
> - **Solution**: Remove `_invalidate_bus_cache()` and `_invalidate_driver_cache()` from `update_location`. The listing endpoints will still return cached lists that refresh automatically after their timeout (5s for active buses, 8s for all buses). Real-time map updates are completely unaffected because they are broadcasted instantly over WebSockets.

---

## Proposed Changes

### Django Backend

#### [MODIFY] [views.py](file:///D:/edit26.12.2025-main/Buses_BACK_END-main/bus_tracking/views.py)

1. **Optimize `_ordered_stops_for_line`**:
   Introduce cache checking/setting using versioned cache key:
   ```python
   def _ordered_stops_for_line(bus_line: BusLine) -> List[BusLineStop]:
       if not bus_line:
           return []
       version = _get_cache_version('bus-lines')
       cache_key = f"bus_line_stops:v{version}:{bus_line.route_id}"
       cached = cache.get(cache_key)
       if cached is not None:
           return cached
       
       stops = list(BusLineStop.objects.filter(bus_line=bus_line).select_related('bus_stop__location').order_by('order'))
       cache.set(cache_key, stops, 3600)  # Cache for 1 hour
       return stops
   ```

2. **Refactor `update_location`**:
   - Fetch `ordered_stops = _ordered_stops_for_line(bus.bus_line)` once at the top of the function.
   - Reuse this list for snapping logic, ETA calculations, and off-route alert checking.
   - Remove lines calling `_invalidate_bus_cache()` and `_invalidate_driver_cache()`.

---

## Verification Plan

### Automated Verification
* We will write a lightweight unit test or script to:
  - Verify that `_ordered_stops_for_line` returns cached results after the first database query.
  - Verify that modifying a route/stop bumps the `'bus-lines'` cache version and correctly invalidates the cached stops list.
  - Assert that calling `/api/buses/active/` reads from cache when multiple location updates are being written.

### Manual Verification
* Monitor database logs or query count during location updates.
* Verify that the bus coordinates on the passenger application's live map still update smoothly via WebSocket even though HTTP API caching is active.
