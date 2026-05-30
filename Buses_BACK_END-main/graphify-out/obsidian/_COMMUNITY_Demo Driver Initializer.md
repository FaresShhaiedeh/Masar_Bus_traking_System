---
type: community
cohesion: 1.00
members: 2
---

# Demo Driver Initializer

**Cohesion:** 1.00 - tightly connected
**Members:** 2 nodes

## Members
- [[Create driver with valid API token for bus 123]] - rationale - archive/create_demo_driver.py
- [[create_demo_driver()]] - code - archive/create_demo_driver.py

## Live Query (requires Dataview plugin)

```dataview
TABLE source_file, type FROM #community/Demo_Driver_Initializer
SORT file.name ASC
```

## Connections to other communities
- 1 edge to [[_COMMUNITY_Core Models & Admin Interface]]

## Top bridge nodes
- [[create_demo_driver()]] - degree 2, connects to 1 community