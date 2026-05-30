---
type: community
cohesion: 0.29
members: 8
---

# Django Management Commands

**Cohesion:** 0.29 - loosely connected
**Members:** 8 nodes

## Members
- [[._check_inactive_buses()]] - code - bus_tracking/management/commands/monitor_inactive_buses.py
- [[.add_arguments()]] - code - bus_tracking/management/commands/monitor_inactive_buses.py
- [[.handle()]] - code - bus_tracking/management/commands/monitor_inactive_buses.py
- [[BaseCommand]] - code
- [[Command]] - code - bus_tracking/management/commands/monitor_inactive_buses.py
- [[monitor_inactive_buses.py]] - code - bus_tracking/management/commands/monitor_inactive_buses.py
- [[فحص الباصات وإرسال bus_inactive للتي توقفت]] - rationale - bus_tracking/management/commands/monitor_inactive_buses.py
- [[مراقب الباصات غير النشطة - يرسل bus_inactive عبر WebSocket Bus Staleness Monitor]] - rationale - bus_tracking/management/commands/monitor_inactive_buses.py

## Live Query (requires Dataview plugin)

```dataview
TABLE source_file, type FROM #community/Django_Management_Commands
SORT file.name ASC
```

## Connections to other communities
- 4 edges to [[_COMMUNITY_Core Models & Admin Interface]]

## Top bridge nodes
- [[Command]] - degree 7, connects to 1 community
- [[monitor_inactive_buses.py]] - degree 4, connects to 1 community