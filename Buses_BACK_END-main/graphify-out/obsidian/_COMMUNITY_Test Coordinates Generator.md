---
type: community
cohesion: 1.00
members: 2
---

# Test Coordinates Generator

**Cohesion:** 1.00 - tightly connected
**Members:** 2 nodes

## Members
- [[random_lat_lon()]] - code - archive/generate_test_data.py
- [[توليد إحداثيات عشوائية ضمن حدود اللاذقية]] - rationale - archive/generate_test_data.py

## Live Query (requires Dataview plugin)

```dataview
TABLE source_file, type FROM #community/Test_Coordinates_Generator
SORT file.name ASC
```

## Connections to other communities
- 1 edge to [[_COMMUNITY_Core Models & Admin Interface]]

## Top bridge nodes
- [[random_lat_lon()]] - degree 2, connects to 1 community