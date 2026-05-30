---
type: community
cohesion: 0.13
members: 22
---

# Dashboard Web Views & Custom Webhooks

**Cohesion:** 0.13 - loosely connected
**Members:** 22 nodes

## Members
- [[Simple endpoint for submitting complaints (no authentication required).     نقطة]] - rationale - bus_tracking/views.py
- [[__init__.py_1]] - code - bus_tracking/__init__.py
- [[admin_dashboard()]] - code - bus_tracking/frontend_views.py
- [[custom_logout()]] - code - bus_tracking/urls.py
- [[dashboard_test_view()]] - code - bus_tracking/frontend_views.py
- [[emergency_dispatch()]] - code - bus_tracking/views.py
- [[frontend_views.py]] - code - bus_tracking/frontend_views.py
- [[manage_buses_view()]] - code - bus_tracking/frontend_views.py
- [[manage_complaints_view()]] - code - bus_tracking/frontend_views.py
- [[manage_drivers_view()]] - code - bus_tracking/frontend_views.py
- [[manage_routes_view()]] - code - bus_tracking/frontend_views.py
- [[manage_stops_view()]] - code - bus_tracking/frontend_views.py
- [[n8n Webhook - استقبال التنبؤات من AI     Receives AI predictions from n8n workfl]] - rationale - bus_tracking/views.py
- [[n8n_predictions_webhook()]] - code - bus_tracking/views.py
- [[reports_view()]] - code - bus_tracking/frontend_views.py
- [[route_detail_view()]] - code - bus_tracking/frontend_views.py
- [[routing.py]] - code - bus_tracking/routing.py
- [[send_driver_notification()]] - code - bus_tracking/views.py
- [[submit_complaint()]] - code - bus_tracking/views.py
- [[urls.py_1]] - code - bus_tracking/urls.py
- [[إرسال إشعار لسائق معين     Send notification to a specific driver via WebSocket]] - rationale - bus_tracking/views.py
- [[نشر باص طوارئ لخط مزدحم     Emergency dispatch - send available bus to crowded r]] - rationale - bus_tracking/views.py

## Live Query (requires Dataview plugin)

```dataview
TABLE source_file, type FROM #community/Dashboard_Web_Views__Custom_Webhooks
SORT file.name ASC
```

## Connections to other communities
- 9 edges to [[_COMMUNITY_API ViewSets & Serializers]]
- 5 edges to [[_COMMUNITY_Route Geometry & Metrics Helper Functions]]

## Top bridge nodes
- [[urls.py_1]] - degree 25, connects to 2 communities
- [[submit_complaint()]] - degree 4, connects to 2 communities
- [[emergency_dispatch()]] - degree 3, connects to 1 community
- [[n8n_predictions_webhook()]] - degree 3, connects to 1 community
- [[send_driver_notification()]] - degree 3, connects to 1 community