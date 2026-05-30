---
type: community
cohesion: 0.23
members: 13
---

# Driver Allocation & Cache Invalidation

**Cohesion:** 0.23 - loosely connected
**Members:** 13 nodes

## Members
- [[.create()_1]] - code - bus_tracking/views.py
- [[.destroy()_1]] - code - bus_tracking/views.py
- [[.perform_create()_1]] - code - bus_tracking/views.py
- [[.perform_destroy()_1]] - code - bus_tracking/views.py
- [[.perform_update()_1]] - code - bus_tracking/views.py
- [[.update()_1]] - code - bus_tracking/views.py
- [[Apply daily allocations from n8n by assigning buses to routes.     Expected payl]] - rationale - bus_tracking/views.py
- [[Handle empty qr_code_value to avoid unique constraint violation in SQL Server]] - rationale - bus_tracking/views.py
- [[Handle empty qr_code_value to avoid unique constraint violation in SQL Server_1]] - rationale - bus_tracking/views.py
- [[_invalidate_bus_cache()]] - code - bus_tracking/views.py
- [[_invalidate_driver_cache()]] - code - bus_tracking/views.py
- [[apply_daily_allocations()]] - code - bus_tracking/views.py
- [[issue_access_code()]] - code - bus_tracking/views.py

## Live Query (requires Dataview plugin)

```dataview
TABLE source_file, type FROM #community/Driver_Allocation__Cache_Invalidation
SORT file.name ASC
```

## Connections to other communities
- 6 edges to [[_COMMUNITY_API ViewSets & Serializers]]
- 5 edges to [[_COMMUNITY_Route Geometry & Metrics Helper Functions]]
- 4 edges to [[_COMMUNITY_Stop Mutation & Cache Invalidation]]
- 1 edge to [[_COMMUNITY_ETA Snapping & Realtime Calculations]]
- 1 edge to [[_COMMUNITY_Active Fleet Views & Stop Reports]]

## Top bridge nodes
- [[_invalidate_driver_cache()]] - degree 12, connects to 2 communities
- [[_invalidate_bus_cache()]] - degree 10, connects to 2 communities
- [[apply_daily_allocations()]] - degree 5, connects to 2 communities
- [[.update()_1]] - degree 4, connects to 2 communities
- [[.perform_create()_1]] - degree 4, connects to 1 community