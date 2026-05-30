---
type: community
cohesion: 0.50
members: 5
---

# Driver Access Key Validation

**Cohesion:** 0.50 - moderately connected
**Members:** 5 nodes

## Members
- [[.regenerate_code()]] - code - bus_tracking/models.py
- [[_generate_code()]] - code - bus_tracking/models.py
- [[_is_simple_pattern()]] - code - bus_tracking/models.py
- [[issue_for_driver()]] - code - bus_tracking/models.py
- [[إعادة توليد رمز الدخول الرباعي للسائق.         يُلغي الرمز القديم ويُنشئ رمزاً ج]] - rationale - bus_tracking/models.py

## Live Query (requires Dataview plugin)

```dataview
TABLE source_file, type FROM #community/Driver_Access_Key_Validation
SORT file.name ASC
```

## Connections to other communities
- 4 edges to [[_COMMUNITY_Core Models & Admin Interface]]

## Top bridge nodes
- [[.regenerate_code()]] - degree 4, connects to 1 community
- [[_generate_code()]] - degree 3, connects to 1 community
- [[_is_simple_pattern()]] - degree 3, connects to 1 community
- [[issue_for_driver()]] - degree 3, connects to 1 community