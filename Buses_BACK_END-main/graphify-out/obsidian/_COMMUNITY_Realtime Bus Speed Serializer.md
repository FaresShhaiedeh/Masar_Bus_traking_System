---
type: community
cohesion: 0.25
members: 8
---

# Realtime Bus Speed Serializer

**Cohesion:** 0.25 - loosely connected
**Members:** 8 nodes

## Members
- [[._get_latest_log_fields()]] - code - bus_tracking/serializers.py
- [[.get_current_speed()_1]] - code - bus_tracking/serializers.py
- [[.get_is_active()_1]] - code - bus_tracking/serializers.py
- [[.get_last_update()]] - code - bus_tracking/serializers.py
- [[Return latest timestampspeed either from queryset annotations or cached DB look]] - rationale - bus_tracking/serializers.py
- [[إرجاع السرعة الحالية من آخر تحديث]] - rationale - bus_tracking/serializers.py
- [[إرجاع وقت آخر تحديث موقع]] - rationale - bus_tracking/serializers.py
- [[الباص يعتبر نشط إذا أرسل تطبيق السائق موقع خلال آخر دقيقة         Bus is active]] - rationale - bus_tracking/serializers.py

## Live Query (requires Dataview plugin)

```dataview
TABLE source_file, type FROM #community/Realtime_Bus_Speed_Serializer
SORT file.name ASC
```

## Connections to other communities
- 4 edges to [[_COMMUNITY_API ViewSets & Serializers]]

## Top bridge nodes
- [[._get_latest_log_fields()]] - degree 5, connects to 1 community
- [[.get_current_speed()_1]] - degree 3, connects to 1 community
- [[.get_is_active()_1]] - degree 3, connects to 1 community
- [[.get_last_update()]] - degree 3, connects to 1 community