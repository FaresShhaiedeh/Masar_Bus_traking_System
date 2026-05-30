---
type: community
cohesion: 0.15
members: 17
---

# ETA Snapping & Realtime Calculations

**Cohesion:** 0.15 - loosely connected
**Members:** 17 nodes

## Members
- [[.post()]] - code - bus_tracking/views.py
- [[.test_ordered_stops_is_cached()]] - code - bus_tracking/tests.py
- [[Given a starting point (lat, lon) and an ordered list of BusLineStop, compute cu]] - rationale - bus_tracking/views.py
- [[Normalize license plates by stripping separators and upper-casing alphanumerics.]] - rationale - bus_tracking/views.py
- [[Read TokenBearer authorization header and return the token value.]] - rationale - bus_tracking/views.py
- [[Reject suspicious SQL payloads before touching the database layer.]] - rationale - bus_tracking/views.py
- [[Returns the latest reported speed for a bus in kmh.     Falls back to default_s]] - rationale - bus_tracking/views.py
- [[_compute_cumulative_distances_from_point()]] - code - bus_tracking/views.py
- [[_ensure_safe_input()]] - code - bus_tracking/views.py
- [[_extract_driver_token()]] - code - bus_tracking/views.py
- [[_get_cache_version()]] - code - bus_tracking/views.py
- [[_latest_speed_kmh()]] - code - bus_tracking/views.py
- [[_normalize_plate()]] - code - bus_tracking/views.py
- [[_ordered_stops_for_line()]] - code - bus_tracking/views.py
- [[eta()]] - code - bus_tracking/views.py
- [[stops_with_eta()]] - code - bus_tracking/views.py
- [[update_location()]] - code - bus_tracking/views.py

## Live Query (requires Dataview plugin)

```dataview
TABLE source_file, type FROM #community/ETA_Snapping__Realtime_Calculations
SORT file.name ASC
```

## Connections to other communities
- 14 edges to [[_COMMUNITY_Route Geometry & Metrics Helper Functions]]
- 2 edges to [[_COMMUNITY_Core Models & Admin Interface]]
- 2 edges to [[_COMMUNITY_Stop Mutation & Cache Invalidation]]
- 2 edges to [[_COMMUNITY_Active Fleet Views & Stop Reports]]
- 1 edge to [[_COMMUNITY_API ViewSets & Serializers]]
- 1 edge to [[_COMMUNITY_Driver Allocation & Cache Invalidation]]

## Top bridge nodes
- [[update_location()]] - degree 11, connects to 3 communities
- [[_ordered_stops_for_line()]] - degree 8, connects to 3 communities
- [[_get_cache_version()]] - degree 4, connects to 3 communities
- [[_compute_cumulative_distances_from_point()]] - degree 6, connects to 1 community
- [[_ensure_safe_input()]] - degree 5, connects to 1 community