---
type: community
cohesion: 1.00
members: 2
---

# Driver Key Issuing System

**Cohesion:** 1.00 - tightly connected
**Members:** 2 nodes

## Members
- [[.issue_token()]] - code - bus_tracking/models.py
- [[Ensure the driver has a stable API token.]] - rationale - bus_tracking/models.py

## Live Query (requires Dataview plugin)

```dataview
TABLE source_file, type FROM #community/Driver_Key_Issuing_System
SORT file.name ASC
```

## Connections to other communities
- 1 edge to [[_COMMUNITY_Core Models & Admin Interface]]

## Top bridge nodes
- [[.issue_token()]] - degree 2, connects to 1 community