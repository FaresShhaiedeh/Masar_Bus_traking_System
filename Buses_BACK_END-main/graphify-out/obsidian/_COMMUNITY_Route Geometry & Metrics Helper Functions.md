---
type: community
cohesion: 0.14
members: 19
---

# Route Geometry & Metrics Helper Functions

**Cohesion:** 0.14 - loosely connected
**Members:** 19 nodes

## Members
- [[TODO إرسال عبر WebSocket (يحتاج تفعيل channels)]] - rationale - bus_tracking/views.py
- [[Fast aggregate metrics endpoint used by dashboard startup and refresh.]] - rationale - bus_tracking/views.py
- [[Projects GPS point (point_lat, point_lon) onto segment (A - B).     Returns (s]] - rationale - bus_tracking/views.py
- [[_find_bus_position_on_route()]] - code - bus_tracking/views.py
- [[_get_period_range()]] - code - bus_tracking/views.py
- [[_point_to_segment_distance()]] - code - bus_tracking/views.py
- [[_snap_point_to_segment()]] - code - bus_tracking/views.py
- [[_sum_distance_from_logs()]] - code - bus_tracking/views.py
- [[bus_distance_report()]] - code - bus_tracking/views.py
- [[dashboard_metrics()]] - code - bus_tracking/views.py
- [[haversine()]] - code - bus_tracking/views.py
- [[pending()]] - code - bus_tracking/views.py
- [[regenerate_access_code()]] - code - bus_tracking/views.py
- [[reject()]] - code - bus_tracking/views.py
- [[resolve()]] - code - bus_tracking/views.py
- [[stops_with_order()]] - code - bus_tracking/views.py
- [[views.py]] - code - bus_tracking/views.py
- [[تحديد موقع الباص على المسار - بين أي محطتين.     Find which segment the bus is o]] - rationale - bus_tracking/views.py
- [[حساب أقرب مسافة من نقطة إلى مقطع خطي (بين محطتين).     Calculate the perpendicul]] - rationale - bus_tracking/views.py

## Live Query (requires Dataview plugin)

```dataview
TABLE source_file, type FROM #community/Route_Geometry__Metrics_Helper_Functions
SORT file.name ASC
```

## Connections to other communities
- 29 edges to [[_COMMUNITY_API ViewSets & Serializers]]
- 14 edges to [[_COMMUNITY_ETA Snapping & Realtime Calculations]]
- 10 edges to [[_COMMUNITY_Active Fleet Views & Stop Reports]]
- 9 edges to [[_COMMUNITY_Core Models & Admin Interface]]
- 6 edges to [[_COMMUNITY_Stop Mutation & Cache Invalidation]]
- 5 edges to [[_COMMUNITY_Dashboard Web Views & Custom Webhooks]]
- 5 edges to [[_COMMUNITY_Driver Allocation & Cache Invalidation]]

## Top bridge nodes
- [[views.py]] - degree 79, connects to 7 communities
- [[haversine()]] - degree 7, connects to 2 communities
- [[bus_distance_report()]] - degree 4, connects to 1 community
- [[_find_bus_position_on_route()]] - degree 4, connects to 1 community
- [[_snap_point_to_segment()]] - degree 4, connects to 1 community