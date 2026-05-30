---
type: community
cohesion: 0.22
members: 9
---

# System Documentation & Requirements

**Cohesion:** 0.22 - loosely connected
**Members:** 9 nodes

## Members
- [[Bus Tracking System Backend]] - document - README.md
- [[BusLineStop Database Design]] - document - archive/BUS_LINE_STOPS_README.md
- [[Driver Device Binding Mechanism]] - rationale - README.md
- [[ETA Calculation Engine]] - rationale - README.md
- [[MSSQL Integration Quickstart]] - document - archive/SQL_SERVER_QUICKSTART.md
- [[MSSQL Server TCPIP Setup]] - document - archive/SQL_SERVER_SETUP.md
- [[Mock Data Generation Process]] - document - archive/README_TEST_DATA.md
- [[Python Package Requirements]] - document - requirements.txt
- [[Simplified Python Dependencies]] - document - archive/requirements_simple.txt

## Live Query (requires Dataview plugin)

```dataview
TABLE source_file, type FROM #community/System_Documentation__Requirements
SORT file.name ASC
```
