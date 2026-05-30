---
type: community
cohesion: 0.06
members: 101
---

# Core Models & Admin Interface

**Cohesion:** 0.06 - loosely connected
**Members:** 101 nodes

## Members
- [[.__str__()_4]] - code - bus_tracking/models.py
- [[.__str__()_1]] - code - bus_tracking/models.py
- [[.__str__()_3]] - code - bus_tracking/models.py
- [[.__str__()_7]] - code - bus_tracking/models.py
- [[.__str__()_2]] - code - bus_tracking/models.py
- [[.__str__()_5]] - code - bus_tracking/models.py
- [[.__str__()_6]] - code - bus_tracking/models.py
- [[.__str__()]] - code - bus_tracking/models.py
- [[.delete_model()]] - code - bus_tracking/admin.py
- [[.get_access_code()]] - code - bus_tracking/admin.py
- [[.get_last_code_change()]] - code - bus_tracking/admin.py
- [[.get_lines_count()]] - code - bus_tracking/admin.py
- [[.get_queryset()]] - code - bus_tracking/admin.py
- [[.get_queryset()_1]] - code - bus_tracking/admin.py
- [[.get_stops_count()]] - code - bus_tracking/admin.py
- [[.has_add_permission()]] - code - bus_tracking/admin.py
- [[.setUp()_2]] - code - bus_tracking/tests.py
- [[.setUp()_1]] - code - bus_tracking/tests.py
- [[.setUp()]] - code - bus_tracking/tests.py
- [[.test_driver_login_allows_new_device_after_reset()]] - code - bus_tracking/tests.py
- [[.test_driver_login_binds_device()]] - code - bus_tracking/tests.py
- [[.test_driver_login_blocks_second_device_without_reset()]] - code - bus_tracking/tests.py
- [[.test_location_snapping_outside_threshold()]] - code - bus_tracking/tests.py
- [[.test_location_snapping_within_threshold()]] - code - bus_tracking/tests.py
- [[.test_update_location_rejects_wrong_device()]] - code - bus_tracking/tests.py
- [[.test_update_location_requires_driver_token()]] - code - bus_tracking/tests.py
- [[APITestCase]] - code
- [[AlertAdmin]] - code - bus_tracking/admin.py
- [[BackendPerformanceTests]] - code - bus_tracking/tests.py
- [[Bus]] - code - bus_tracking/models.py
- [[BusAdmin]] - code - bus_tracking/admin.py
- [[BusLine]] - code - bus_tracking/models.py
- [[BusLineAdmin]] - code - bus_tracking/admin.py
- [[BusLineBriefSerializer]] - code - bus_tracking/serializers.py
- [[BusLineStop]] - code - bus_tracking/models.py
- [[BusLineStopAdmin]] - code - bus_tracking/admin.py
- [[BusLineStopInline]] - code - bus_tracking/admin.py
- [[BusLineStopSerializer]] - code - bus_tracking/serializers.py
- [[BusLocationLog]] - code - bus_tracking/models.py
- [[BusLocationLogAdmin]] - code - bus_tracking/admin.py
- [[BusRouteSnappingTests]] - code - bus_tracking/tests.py
- [[BusStop]] - code - bus_tracking/models.py
- [[BusStopAdmin]] - code - bus_tracking/admin.py
- [[Compact bus snapshot for driver list endpoints.]] - rationale - bus_tracking/serializers.py
- [[Compact route representation for fast bus list endpoints.]] - rationale - bus_tracking/serializers.py
- [[ComplaintAdmin]] - code - bus_tracking/admin.py
- [[Driver]] - code - bus_tracking/models.py
- [[DriverAccessKey]] - code - bus_tracking/models.py
- [[DriverAccessKeyAdmin]] - code - bus_tracking/admin.py
- [[DriverAccessKeyInline]] - code - bus_tracking/admin.py
- [[DriverAdmin]] - code - bus_tracking/admin.py
- [[DriverAssignedBusSerializer]] - code - bus_tracking/serializers.py
- [[DriverSecurityTests]] - code - bus_tracking/tests.py
- [[Intermediate model to link bus lines to stops with a specific order.]] - rationale - bus_tracking/models.py
- [[Location]] - code - bus_tracking/models.py
- [[LocationAdmin]] - code - bus_tracking/admin.py
- [[Meta]] - code - bus_tracking/models.py
- [[Meta_1]] - code - bus_tracking/serializers.py
- [[Represents a historical log of bus locations.]] - rationale - bus_tracking/models.py
- [[Represents bus drivers in the system.]] - rationale - bus_tracking/models.py
- [[Represents bus routes.]] - rationale - bus_tracking/models.py
- [[Represents bus stops.]] - rationale - bus_tracking/models.py
- [[Represents geographic coordinates (latitude and longitude).]] - rationale - bus_tracking/models.py
- [[Represents individual buses in the system.]] - rationale - bus_tracking/models.py
- [[Script to setup bus line stops with proper order and timing. Run python setup_l]] - rationale - archive/setup_line_stops.py
- [[Serializer for individual stop in a line]] - rationale - bus_tracking/serializers.py
- [[Stores secure loginaccess data for each driver including device binding.]] - rationale - bus_tracking/models.py
- [[activate.py]] - code - archive/activate.py
- [[activate_buses.py]] - code - archive/activate_buses.py
- [[add_drivers.py]] - code - archive/add_drivers.py
- [[add_lattakia_buses.py]] - code - archive/add_lattakia_buses.py
- [[add_sample_data.py]] - code - archive/add_sample_data.py
- [[add_simple_data.py]] - code - archive/add_simple_data.py
- [[admin.py]] - code - bus_tracking/admin.py
- [[check.py]] - code - archive/check.py
- [[check_database.py]] - code - archive/check_database.py
- [[check_drivers.py]] - code - archive/check_drivers.py
- [[create_demo_driver.py]] - code - archive/create_demo_driver.py
- [[create_sample_data()]] - code - archive/populate_database.py
- [[delete_selected_stops()]] - code - bus_tracking/admin.py
- [[generate_logs.py]] - code - archive/generate_logs.py
- [[generate_test_data.py]] - code - archive/generate_test_data.py
- [[is_expired()]] - code - bus_tracking/models.py
- [[main()_3]] - code - archive/generate_logs.py
- [[models.py]] - code - bus_tracking/models.py
- [[populate_database.py]] - code - archive/populate_database.py
- [[regenerate_access_codes()]] - code - bus_tracking/admin.py
- [[regenerate_driver_codes()]] - code - bus_tracking/admin.py
- [[reset_device_binding()]] - code - bus_tracking/admin.py
- [[setup_all.py]] - code - archive/setup_all.py
- [[setup_line_stops.py]] - code - archive/setup_line_stops.py
- [[setup_realistic.py]] - code - archive/setup_realistic.py
- [[setup_test2_bus1234.py]] - code - archive/setup_test2_bus1234.py
- [[show_bus_ids.py]] - code - archive/show_bus_ids.py
- [[tests.py]] - code - bus_tracking/tests.py
- [[إنشاء سائق و token للباص 123 (للديمو)]] - rationale - archive/create_demo_driver.py
- [[ربط السائق test_2 بالحافلة 1234]] - rationale - archive/setup_test2_bus1234.py
- [[سكريبت بسيط لإضافة بيانات اختبار - متوافق مع النماذج الحقيقية]] - rationale - archive/add_simple_data.py
- [[سكريبت لإضافة بيانات تجريبية في قاعدة البيانات شغّله مرة واحدة فقط لملء قاعدة ال]] - rationale - archive/populate_database.py
- [[سكريبت لإنشاء بيانات اختبار واقعية لنظام الباصات في اللاذقية 300 باص نشط + 300]] - rationale - archive/generate_test_data.py
- [[سكريبت للتحقق من البيانات الموجودة في قاعدة البيانات]] - rationale - archive/check_database.py

## Live Query (requires Dataview plugin)

```dataview
TABLE source_file, type FROM #community/Core_Models__Admin_Interface
SORT file.name ASC
```

## Connections to other communities
- 215 edges to [[_COMMUNITY_API ViewSets & Serializers]]
- 9 edges to [[_COMMUNITY_Route Geometry & Metrics Helper Functions]]
- 6 edges to [[_COMMUNITY_Route Test Simulation Scripts]]
- 6 edges to [[_COMMUNITY_Realistic Fleet Dataset Generator]]
- 5 edges to [[_COMMUNITY_Bus Movement Simulation Scripts]]
- 4 edges to [[_COMMUNITY_Driver Access Key Validation]]
- 4 edges to [[_COMMUNITY_Django Management Commands]]
- 2 edges to [[_COMMUNITY_ETA Snapping & Realtime Calculations]]
- 1 edge to [[_COMMUNITY_Demo Driver Initializer]]
- 1 edge to [[_COMMUNITY_Test Coordinates Generator]]
- 1 edge to [[_COMMUNITY_Route Stop Setup Utility]]
- 1 edge to [[_COMMUNITY_Driver Key Issuing System]]
- 1 edge to [[_COMMUNITY_Driver Last Login Touch System]]

## Top bridge nodes
- [[Bus]] - degree 70, connects to 6 communities
- [[DriverAccessKey]] - degree 39, connects to 6 communities
- [[BusLine]] - degree 64, connects to 5 communities
- [[Location]] - degree 60, connects to 5 communities
- [[BusLineStop]] - degree 59, connects to 5 communities