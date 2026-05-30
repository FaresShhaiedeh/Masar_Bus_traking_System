---
type: community
cohesion: 0.14
members: 16
---

# WebSocket Server Consumers

**Cohesion:** 0.14 - loosely connected
**Members:** 16 nodes

## Members
- [[.bus_inactive()]] - code - bus_tracking/consumers.py
- [[.bus_location_update()]] - code - bus_tracking/consumers.py
- [[.connect()]] - code - bus_tracking/consumers.py
- [[.disconnect()]] - code - bus_tracking/consumers.py
- [[.receive()]] - code - bus_tracking/consumers.py
- [[Async WebSocket consumer for real-time bus location updates.          Features]] - rationale - bus_tracking/consumers.py
- [[AsyncWebsocketConsumer]] - code
- [[BusLocationConsumer]] - code - bus_tracking/consumers.py
- [[Handle WebSocket connection with authentication.         Client يجب يرسل token ف]] - rationale - bus_tracking/consumers.py
- [[Handle WebSocket disconnection and cleanup.]] - rationale - bus_tracking/consumers.py
- [[Handle bus_inactive event - sent when driver app stops.         يتم استدعاؤها عن]] - rationale - bus_tracking/consumers.py
- [[Handle incoming WebSocket messages from client.         يمكن استخدامه للمستقبل (]] - rationale - bus_tracking/consumers.py
- [[Receive message from group and send to WebSocket client.         يتم استدعاؤها ع]] - rationale - bus_tracking/consumers.py
- [[authenticate_token()]] - code - bus_tracking/consumers.py
- [[consumers.py]] - code - bus_tracking/consumers.py
- [[get_user_from_token()]] - code - bus_tracking/consumers.py

## Live Query (requires Dataview plugin)

```dataview
TABLE source_file, type FROM #community/WebSocket_Server_Consumers
SORT file.name ASC
```
