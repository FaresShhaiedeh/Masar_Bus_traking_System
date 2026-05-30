---
type: community
cohesion: 1.00
members: 2
---

# Route Stop Setup Utility

**Cohesion:** 1.00 - tightly connected
**Members:** 2 nodes

## Members
- [[setup_line_stops()]] - code - archive/setup_line_stops.py
- [[إعداد ترتيب المواقف لكل خط مع الأوقات المتوقعة]] - rationale - archive/setup_line_stops.py

## Live Query (requires Dataview plugin)

```dataview
TABLE source_file, type FROM #community/Route_Stop_Setup_Utility
SORT file.name ASC
```

## Connections to other communities
- 1 edge to [[_COMMUNITY_Core Models & Admin Interface]]

## Top bridge nodes
- [[setup_line_stops()]] - degree 2, connects to 1 community