---
type: community
cohesion: 0.20
members: 18
---

# Active Fleet Views & Stop Reports

**Cohesion:** 0.20 - loosely connected
**Members:** 18 nodes

## Members
- [[._limited_queryset()]] - code - bus_tracking/views.py
- [[.get_queryset()_5]] - code - bus_tracking/views.py
- [[.get_queryset()_2]] - code - bus_tracking/views.py
- [[.get_queryset()_6]] - code - bus_tracking/views.py
- [[.get_serializer_class()_2]] - code - bus_tracking/views.py
- [[.get_serializer_class()]] - code - bus_tracking/views.py
- [[.list()_3]] - code - bus_tracking/views.py
- [[.list()_1]] - code - bus_tracking/views.py
- [[.list()]] - code - bus_tracking/views.py
- [[.list()_2]] - code - bus_tracking/views.py
- [[.list()_4]] - code - bus_tracking/views.py
- [[API endpoint for n8n to fetch completed tripslogs in the last X hours     to an]] - rationale - bus_tracking/views.py
- [[_build_cache_key()]] - code - bus_tracking/views.py
- [[_is_truthy()]] - code - bus_tracking/views.py
- [[_parse_limit()]] - code - bus_tracking/views.py
- [[active_buses()]] - code - bus_tracking/views.py
- [[fleet_performance()]] - code - bus_tracking/views.py
- [[stop_frequency_report()]] - code - bus_tracking/views.py

## Live Query (requires Dataview plugin)

```dataview
TABLE source_file, type FROM #community/Active_Fleet_Views__Stop_Reports
SORT file.name ASC
```

## Connections to other communities
- 11 edges to [[_COMMUNITY_API ViewSets & Serializers]]
- 10 edges to [[_COMMUNITY_Route Geometry & Metrics Helper Functions]]
- 2 edges to [[_COMMUNITY_ETA Snapping & Realtime Calculations]]
- 1 edge to [[_COMMUNITY_Driver Allocation & Cache Invalidation]]

## Top bridge nodes
- [[.list()_4]] - degree 8, connects to 3 communities
- [[_build_cache_key()]] - degree 8, connects to 2 communities
- [[_is_truthy()]] - degree 12, connects to 1 community
- [[_parse_limit()]] - degree 7, connects to 1 community
- [[active_buses()]] - degree 5, connects to 1 community