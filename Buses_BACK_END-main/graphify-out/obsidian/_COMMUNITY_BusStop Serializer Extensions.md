---
type: community
cohesion: 0.50
members: 4
---

# BusStop Serializer Extensions

**Cohesion:** 0.50 - moderately connected
**Members:** 4 nodes

## Members
- [[.get_lines()]] - code - bus_tracking/serializers.py
- [[.get_routes()]] - code - bus_tracking/serializers.py
- [[Get all bus lines that pass through this stop with order info (backward compatib]] - rationale - bus_tracking/serializers.py
- [[Get all bus routeslines that pass through this stop]] - rationale - bus_tracking/serializers.py

## Live Query (requires Dataview plugin)

```dataview
TABLE source_file, type FROM #community/BusStop_Serializer_Extensions
SORT file.name ASC
```

## Connections to other communities
- 2 edges to [[_COMMUNITY_API ViewSets & Serializers]]

## Top bridge nodes
- [[.get_lines()]] - degree 3, connects to 1 community
- [[.get_routes()]] - degree 3, connects to 1 community