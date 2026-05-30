---
type: community
cohesion: 1.00
members: 2
---

# Driver Last Login Touch System

**Cohesion:** 1.00 - tightly connected
**Members:** 2 nodes

## Members
- [[.touch_login()]] - code - bus_tracking/models.py
- [[Update last login timestamp and optionally bindupdate the device ID.]] - rationale - bus_tracking/models.py

## Live Query (requires Dataview plugin)

```dataview
TABLE source_file, type FROM #community/Driver_Last_Login_Touch_System
SORT file.name ASC
```

## Connections to other communities
- 1 edge to [[_COMMUNITY_Core Models & Admin Interface]]

## Top bridge nodes
- [[.touch_login()]] - degree 2, connects to 1 community