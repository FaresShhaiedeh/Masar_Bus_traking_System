# Graph Report - D:\edit26.12.2025-main\Buses_BACK_END-main  (2026-05-22)

## Corpus Check
- Corpus is ~36,780 words - fits in a single context window. You may not need a graph.

## Summary
- 458 nodes · 1216 edges · 65 communities (29 shown, 36 thin omitted)
- Extraction: 57% EXTRACTED · 43% INFERRED · 0% AMBIGUOUS · INFERRED: 520 edges (avg confidence: 0.51)
- Token cost: 0 input · 0 output

## Community Hubs (Navigation)
- [[_COMMUNITY_Core Models & Admin Interface|Core Models & Admin Interface]]
- [[_COMMUNITY_API ViewSets & Serializers|API ViewSets & Serializers]]
- [[_COMMUNITY_Dashboard Web Views & Custom Webhooks|Dashboard Web Views & Custom Webhooks]]
- [[_COMMUNITY_Bus Movement Simulation Scripts|Bus Movement Simulation Scripts]]
- [[_COMMUNITY_Route Geometry & Metrics Helper Functions|Route Geometry & Metrics Helper Functions]]
- [[_COMMUNITY_Active Fleet Views & Stop Reports|Active Fleet Views & Stop Reports]]
- [[_COMMUNITY_ETA Snapping & Realtime Calculations|ETA Snapping & Realtime Calculations]]
- [[_COMMUNITY_WebSocket Server Consumers|WebSocket Server Consumers]]
- [[_COMMUNITY_Stop Mutation & Cache Invalidation|Stop Mutation & Cache Invalidation]]
- [[_COMMUNITY_Driver Allocation & Cache Invalidation|Driver Allocation & Cache Invalidation]]
- [[_COMMUNITY_HTML Frontend Templates|HTML Frontend Templates]]
- [[_COMMUNITY_Route Test Simulation Scripts|Route Test Simulation Scripts]]
- [[_COMMUNITY_SQL Server Connection Utilities|SQL Server Connection Utilities]]
- [[_COMMUNITY_Realistic Fleet Dataset Generator|Realistic Fleet Dataset Generator]]
- [[_COMMUNITY_System Documentation & Requirements|System Documentation & Requirements]]
- [[_COMMUNITY_Django Management Commands|Django Management Commands]]
- [[_COMMUNITY_Ngrok Middleware Integration|Ngrok Middleware Integration]]
- [[_COMMUNITY_Realtime Bus Speed Serializer|Realtime Bus Speed Serializer]]
- [[_COMMUNITY_Driver Access Key Validation|Driver Access Key Validation]]
- [[_COMMUNITY_WebSocket Update Listener Script|WebSocket Update Listener Script]]
- [[_COMMUNITY_BusStop Serializer Extensions|BusStop Serializer Extensions]]
- [[_COMMUNITY_WebSocket Monitor Utilities|WebSocket Monitor Utilities]]
- [[_COMMUNITY_Django App Config|Django App Config]]
- [[_COMMUNITY_Django Manage.py Entrypoint|Django Manage.py Entrypoint]]
- [[_COMMUNITY_Simulation Guides|Simulation Guides]]
- [[_COMMUNITY_Demo Driver Initializer|Demo Driver Initializer]]
- [[_COMMUNITY_Test Coordinates Generator|Test Coordinates Generator]]
- [[_COMMUNITY_Route Stop Setup Utility|Route Stop Setup Utility]]
- [[_COMMUNITY_Migration 0001 Initial Schema|Migration 0001 Initial Schema]]
- [[_COMMUNITY_Migration 0005 Complaint Table|Migration 0005 Complaint Table]]
- [[_COMMUNITY_Migration 0008 BusStop Location|Migration 0008 BusStop Location]]
- [[_COMMUNITY_Migration 0009 Unique Together Options|Migration 0009 Unique Together Options]]
- [[_COMMUNITY_Driver Key Issuing System|Driver Key Issuing System]]
- [[_COMMUNITY_Driver Last Login Touch System|Driver Last Login Touch System]]
- [[_COMMUNITY_Django Production Settings|Django Production Settings]]
- [[_COMMUNITY_WSGI Server Configuration|WSGI Server Configuration]]
- [[_COMMUNITY_Migration 0002 Driver Table|Migration 0002 Driver Table]]
- [[_COMMUNITY_Migration 0003 Driver License Nullable|Migration 0003 Driver License Nullable]]
- [[_COMMUNITY_Migration 0004 BusLineStop Ordering Options|Migration 0004 BusLineStop Ordering Options]]
- [[_COMMUNITY_Migration 0006 DriverAccessKey Table|Migration 0006 DriverAccessKey Table]]
- [[_COMMUNITY_Migration 0007 DriverAccessKey Expiry Field|Migration 0007 DriverAccessKey Expiry Field]]
- [[_COMMUNITY_Migration 0010 Database Indexing Optimization|Migration 0010 Database Indexing Optimization]]
- [[_COMMUNITY_Django Admin Extensions|Django Admin Extensions]]
- [[_COMMUNITY_Django Admin Extensions|Django Admin Extensions]]
- [[_COMMUNITY_Django Admin Extensions|Django Admin Extensions]]
- [[_COMMUNITY_System Component 50|System Component 50]]
- [[_COMMUNITY_System Component 51|System Component 51]]
- [[_COMMUNITY_System Component 52|System Component 52]]
- [[_COMMUNITY_Views Extension Logic|Views Extension Logic]]
- [[_COMMUNITY_Views Extension Logic|Views Extension Logic]]
- [[_COMMUNITY_Views Extension Logic|Views Extension Logic]]
- [[_COMMUNITY_Views Extension Logic|Views Extension Logic]]
- [[_COMMUNITY_Views Extension Logic|Views Extension Logic]]
- [[_COMMUNITY_Views Extension Logic|Views Extension Logic]]
- [[_COMMUNITY_Views Extension Logic|Views Extension Logic]]
- [[_COMMUNITY_Views Extension Logic|Views Extension Logic]]
- [[_COMMUNITY_System Component 64|System Component 64]]

## God Nodes (most connected - your core abstractions)
1. `Bus` - 70 edges
2. `BusLine` - 64 edges
3. `Location` - 60 edges
4. `BusLineStop` - 59 edges
5. `BusStop` - 58 edges
6. `Driver` - 57 edges
7. `BusLocationLog` - 54 edges
8. `Alert` - 48 edges
9. `Complaint` - 44 edges
10. `DriverAccessKey` - 39 edges

## Surprising Connections (you probably didn't know these)
- `Python Package Requirements` --semantically_similar_to--> `Simplified Python Dependencies`  [INFERRED] [semantically similar]
  requirements.txt → archive/requirements_simple.txt
- `Bus Tracking System Backend` --references--> `MSSQL Integration Quickstart`  [INFERRED]
  README.md → archive/SQL_SERVER_QUICKSTART.md
- `BusLineStop Database Design` --references--> `Bus Tracking System Backend`  [INFERRED]
  archive/BUS_LINE_STOPS_README.md → README.md
- `main()` --calls--> `BusLocationLog`  [EXTRACTED]
  archive/generate_logs.py → bus_tracking/models.py
- `Bus Tracking System Backend` --references--> `Python Package Requirements`  [EXTRACTED]
  README.md → requirements.txt

## Hyperedges (group relationships)
- **SQL Server Database Integration** — readme_bus_tracking_system, sql_server_quickstart_db, sql_server_setup_instructions [EXTRACTED 1.00]
- **Leaflet OpenStreetMap Integration** — dashboard_content_metrics, manage_stops_template, test_map_template, dashboard_test_map [INFERRED 0.85]
- **Django Admin Dashboard Layout Extensions** — admin_dashboard_layout, dashboard_content_metrics, manage_buses_template, manage_complaints_template, manage_drivers_template, manage_routes_template, manage_stops_template, reports_template, route_detail_template [EXTRACTED 1.00]
- **Leaflet OpenStreetMap Integration** — dashboard_content_metrics, manage_stops_template, test_map_template, dashboard_test_map [INFERRED 0.85]
- **Django Admin Dashboard Layout Extensions** — admin_dashboard_layout, dashboard_content_metrics, manage_buses_template, manage_complaints_template, manage_drivers_template, manage_routes_template, manage_stops_template, reports_template, route_detail_template [EXTRACTED 1.00]
- **SQL Server Database Integration** — readme_bus_tracking_system, sql_server_quickstart_db, sql_server_setup_instructions [EXTRACTED 1.00]

## Communities (65 total, 36 thin omitted)

### Community 0 - "Core Models & Admin Interface"
Cohesion: 0.06
Nodes (48): APITestCase, سكريبت بسيط لإضافة بيانات اختبار - متوافق مع النماذج الحقيقية, سكريبت للتحقق من البيانات الموجودة في قاعدة البيانات, إنشاء سائق و token للباص 123 (للديمو), main(), سكريبت لإنشاء بيانات اختبار واقعية لنظام الباصات في اللاذقية 300 باص نشط + 300, سكريبت لإضافة بيانات تجريبية في قاعدة البيانات شغّله مرة واحدة فقط لملء قاعدة ال, Script to setup bus line stops with proper order and timing. Run: python setup_l (+40 more)

### Community 1 - "API ViewSets & Serializers"
Cohesion: 0.12
Nodes (41): APIView, Alert, Complaint, Represents alerts generated by the system., Represents user complaints about buses or drivers.     شكاوي المستخدمين, ActiveBusSerializer, AlertListSerializer, AlertSerializer (+33 more)

### Community 2 - "Dashboard Web Views & Custom Webhooks"
Cohesion: 0.13
Nodes (17): admin_dashboard(), dashboard_test_view(), manage_buses_view(), manage_complaints_view(), manage_drivers_view(), manage_routes_view(), manage_stops_view(), reports_view() (+9 more)

### Community 3 - "Bus Movement Simulation Scripts"
Cohesion: 0.15
Nodes (19): _build_api_url(), _bus_has_field(), calculate_distance(), find_first_line_with_stops(), get_driver_token(), get_line_stops(), get_or_create_demo_bus(), interpolate_position() (+11 more)

### Community 4 - "Route Geometry & Metrics Helper Functions"
Cohesion: 0.14
Nodes (18): bus_distance_report(), dashboard_metrics(), _find_bus_position_on_route(), _get_period_range(), haversine(), pending(), _point_to_segment_distance(), حساب أقرب مسافة من نقطة إلى مقطع خطي (بين محطتين).     Calculate the perpendicul (+10 more)

### Community 5 - "Active Fleet Views & Stop Reports"
Cohesion: 0.20
Nodes (7): active_buses(), _build_cache_key(), fleet_performance(), _is_truthy(), _parse_limit(), API endpoint for n8n to fetch completed trips/logs in the last X hours     to an, stop_frequency_report()

### Community 6 - "ETA Snapping & Realtime Calculations"
Cohesion: 0.15
Nodes (15): _compute_cumulative_distances_from_point(), _ensure_safe_input(), eta(), _extract_driver_token(), _get_cache_version(), _latest_speed_kmh(), _normalize_plate(), _ordered_stops_for_line() (+7 more)

### Community 7 - "WebSocket Server Consumers"
Cohesion: 0.14
Nodes (10): AsyncWebsocketConsumer, authenticate_token(), BusLocationConsumer, get_user_from_token(), Receive message from group and send to WebSocket client.         يتم استدعاؤها ع, Handle bus_inactive event - sent when driver app stops.         يتم استدعاؤها عن, Async WebSocket consumer for real-time bus location updates.          Features:, Handle WebSocket connection with authentication.         Client يجب يرسل token ف (+2 more)

### Community 8 - "Stop Mutation & Cache Invalidation"
Cohesion: 0.17
Nodes (8): add_stop(), _bump_cache_version(), bus_line_stop_detail_view(), _invalidate_busline_cache(), _invalidate_busstop_cache(), Handles deleting a specific BusLineStop entry., تقديم شكوى جديدة         Submit a new complaint, update_stops()

### Community 9 - "Driver Allocation & Cache Invalidation"
Cohesion: 0.23
Nodes (7): apply_daily_allocations(), _invalidate_bus_cache(), _invalidate_driver_cache(), issue_access_code(), Handle empty qr_code_value to avoid unique constraint violation in SQL Server, Handle empty qr_code_value to avoid unique constraint violation in SQL Server, Apply daily allocations from n8n by assigning buses to routes.     Expected payl

### Community 10 - "HTML Frontend Templates"
Cohesion: 0.22
Nodes (11): Admin Dashboard Base Layout, Dashboard Content View, Dashboard Map Verification View, Manage Buses Template, Manage Complaints Template, Manage Drivers Template, Manage Routes Template, Manage Stops Template (+3 more)

### Community 11 - "Route Test Simulation Scripts"
Cohesion: 0.33
Nodes (10): _build_api_url(), ensure_driver_token(), _extract_stop_coords(), find_line_with_stops(), get_or_create_bus(), interpolate(), main(), Demo: move one bus along a single line multiple times. (+2 more)

### Community 12 - "SQL Server Connection Utilities"
Cohesion: 0.25
Nodes (10): main(), Enhanced SQL Server Connection Test for Bus Tracking System  This script tests t, Check if the database exists., Check if ODBC drivers are installed., Check Django database settings., Test actual database connection., test_connection(), test_database_exists() (+2 more)

### Community 13 - "Realistic Fleet Dataset Generator"
Cohesion: 0.31
Nodes (9): allocate_buses_per_line(), clamp(), jitter_coordinates(), main(), projection_t_and_distance(), Generate a realistic synthetic dataset for Latakia operations: - 30 bus lines, Apply random jitter in meters around a coordinate and clamp to city bounds., Return projection t and distance to segment in degrees (planar approximation). (+1 more)

### Community 14 - "System Documentation & Requirements"
Cohesion: 0.22
Nodes (9): BusLineStop Database Design, Bus Tracking System Backend, Driver Device Binding Mechanism, ETA Calculation Engine, Mock Data Generation Process, Python Package Requirements, Simplified Python Dependencies, MSSQL Integration Quickstart (+1 more)

### Community 15 - "Django Management Commands"
Cohesion: 0.29
Nodes (4): BaseCommand, Command, مراقب الباصات غير النشطة - يرسل bus_inactive عبر WebSocket Bus Staleness Monitor, فحص الباصات وإرسال bus_inactive للتي توقفت

### Community 16 - "Ngrok Middleware Integration"
Cohesion: 0.25
Nodes (4): NgrokHeaderMiddleware, Middleware for handling ngrok and CORS headers, Add ngrok header to bypass browser warning, Middleware to handle ngrok browser warning by adding required header

### Community 17 - "Realtime Bus Speed Serializer"
Cohesion: 0.25
Nodes (4): Return latest timestamp/speed either from queryset annotations or cached DB look, الباص يعتبر نشط إذا أرسل تطبيق السائق موقع خلال آخر دقيقة         Bus is active, إرجاع وقت آخر تحديث موقع, إرجاع السرعة الحالية من آخر تحديث

### Community 18 - "Driver Access Key Validation"
Cohesion: 0.50
Nodes (4): _generate_code(), _is_simple_pattern(), issue_for_driver(), إعادة توليد رمز الدخول الرباعي للسائق.         يُلغي الرمز القديم ويُنشئ رمزاً ج

### Community 19 - "WebSocket Update Listener Script"
Cohesion: 0.50
Nodes (3): listen_to_bus_updates(), اختبار الاتصال بـ WebSocket من Python يستمع لتحديثات مواقع الحافلات المباشرة, الاتصال بـ WebSocket والاستماع للتحديثات

### Community 24 - "Simulation Guides"
Cohesion: 1.00
Nodes (3): Bus Live Location Simulation, North Ring Line Demo Setup, WebSocket Test Page Template

## Knowledge Gaps
- **20 isolated node(s):** `Meta`, `Migration`, `Migration`, `Migration`, `Migration` (+15 more)
  These have ≤1 connection - possible missing edges or undocumented components.
- **36 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `Bus` connect `Core Models & Admin Interface` to `API ViewSets & Serializers`, `Bus Movement Simulation Scripts`, `Route Geometry & Metrics Helper Functions`, `Route Test Simulation Scripts`, `Realistic Fleet Dataset Generator`, `Django Management Commands`?**
  _High betweenness centrality (0.078) - this node is a cross-community bridge._
- **Why does `BusLine` connect `Core Models & Admin Interface` to `API ViewSets & Serializers`, `Bus Movement Simulation Scripts`, `Route Geometry & Metrics Helper Functions`, `Route Test Simulation Scripts`, `Realistic Fleet Dataset Generator`?**
  _High betweenness centrality (0.053) - this node is a cross-community bridge._
- **Why does `BusLineStop` connect `Core Models & Admin Interface` to `API ViewSets & Serializers`, `Bus Movement Simulation Scripts`, `Route Geometry & Metrics Helper Functions`, `Route Test Simulation Scripts`, `Realistic Fleet Dataset Generator`?**
  _High betweenness centrality (0.046) - this node is a cross-community bridge._
- **Are the 42 inferred relationships involving `Bus` (e.g. with `BusLineStopInline` and `DriverAccessKeyInline`) actually correct?**
  _`Bus` has 42 INFERRED edges - model-reasoned connections that need verification._
- **Are the 41 inferred relationships involving `BusLine` (e.g. with `BusLineStopInline` and `DriverAccessKeyInline`) actually correct?**
  _`BusLine` has 41 INFERRED edges - model-reasoned connections that need verification._
- **Are the 41 inferred relationships involving `Location` (e.g. with `BusLineStopInline` and `DriverAccessKeyInline`) actually correct?**
  _`Location` has 41 INFERRED edges - model-reasoned connections that need verification._
- **Are the 41 inferred relationships involving `BusLineStop` (e.g. with `BusLineStopInline` and `DriverAccessKeyInline`) actually correct?**
  _`BusLineStop` has 41 INFERRED edges - model-reasoned connections that need verification._