---
type: community
cohesion: 0.17
members: 15
---

# Stop Mutation & Cache Invalidation

**Cohesion:** 0.17 - loosely connected
**Members:** 15 nodes

## Members
- [[.create()]] - code - bus_tracking/views.py
- [[.create()_2]] - code - bus_tracking/views.py
- [[.destroy()]] - code - bus_tracking/views.py
- [[.perform_create()]] - code - bus_tracking/views.py
- [[.perform_destroy()]] - code - bus_tracking/views.py
- [[.perform_update()]] - code - bus_tracking/views.py
- [[.update()]] - code - bus_tracking/views.py
- [[Handles deleting a specific BusLineStop entry.]] - rationale - bus_tracking/views.py
- [[_bump_cache_version()]] - code - bus_tracking/views.py
- [[_invalidate_busline_cache()]] - code - bus_tracking/views.py
- [[_invalidate_busstop_cache()]] - code - bus_tracking/views.py
- [[add_stop()]] - code - bus_tracking/views.py
- [[bus_line_stop_detail_view()]] - code - bus_tracking/views.py
- [[update_stops()]] - code - bus_tracking/views.py
- [[تقديم شكوى جديدة         Submit a new complaint]] - rationale - bus_tracking/views.py

## Live Query (requires Dataview plugin)

```dataview
TABLE source_file, type FROM #community/Stop_Mutation__Cache_Invalidation
SORT file.name ASC
```

## Connections to other communities
- 8 edges to [[_COMMUNITY_API ViewSets & Serializers]]
- 6 edges to [[_COMMUNITY_Route Geometry & Metrics Helper Functions]]
- 4 edges to [[_COMMUNITY_Driver Allocation & Cache Invalidation]]
- 2 edges to [[_COMMUNITY_ETA Snapping & Realtime Calculations]]

## Top bridge nodes
- [[_bump_cache_version()]] - degree 6, connects to 3 communities
- [[_invalidate_busline_cache()]] - degree 14, connects to 2 communities
- [[.create()_2]] - degree 8, connects to 2 communities
- [[add_stop()]] - degree 3, connects to 1 community
- [[bus_line_stop_detail_view()]] - degree 3, connects to 1 community