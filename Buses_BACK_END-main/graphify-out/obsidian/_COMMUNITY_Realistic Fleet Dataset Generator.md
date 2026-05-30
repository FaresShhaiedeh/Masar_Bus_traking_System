---
type: community
cohesion: 0.31
members: 10
---

# Realistic Fleet Dataset Generator

**Cohesion:** 0.31 - loosely connected
**Members:** 10 nodes

## Members
- [[Apply random jitter in meters around a coordinate and clamp to city bounds.]] - rationale - archive/generate_realistic_700_active_dataset.py
- [[Generate a realistic synthetic dataset for Latakia operations - 30 bus lines]] - rationale - archive/generate_realistic_700_active_dataset.py
- [[Return projection t and distance to segment in degrees (planar approximation).]] - rationale - archive/generate_realistic_700_active_dataset.py
- [[Weighted allocation to keep central lines denser and preserve exact total.]] - rationale - archive/generate_realistic_700_active_dataset.py
- [[allocate_buses_per_line()]] - code - archive/generate_realistic_700_active_dataset.py
- [[clamp()]] - code - archive/generate_realistic_700_active_dataset.py
- [[generate_realistic_700_active_dataset.py]] - code - archive/generate_realistic_700_active_dataset.py
- [[jitter_coordinates()]] - code - archive/generate_realistic_700_active_dataset.py
- [[main()_4]] - code - archive/generate_realistic_700_active_dataset.py
- [[projection_t_and_distance()]] - code - archive/generate_realistic_700_active_dataset.py

## Live Query (requires Dataview plugin)

```dataview
TABLE source_file, type FROM #community/Realistic_Fleet_Dataset_Generator
SORT file.name ASC
```

## Connections to other communities
- 6 edges to [[_COMMUNITY_Core Models & Admin Interface]]

## Top bridge nodes
- [[generate_realistic_700_active_dataset.py]] - degree 12, connects to 1 community