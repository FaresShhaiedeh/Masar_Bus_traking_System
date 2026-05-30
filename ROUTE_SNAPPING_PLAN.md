# 🗺️ Implementation Plan - Backend Route Snapping (Map Matching)

This plan outlines the implementation of **Route Snapping** (Map Matching) on the Django backend. This feature projects raw driver GPS coordinates onto the closest road segment of their active route line, forcing the bus icon to "walk" along the road instead of jumping on top of buildings.

---

## 🎯 The Core Concept
Instead of displaying raw GPS coordinates (which drift and jump over houses), we project the bus onto the road segments defined by the stops of the route:

```
Raw GPS Point (Drifted over a building)
       📍 
       :
       :  (Perpendicular Projection)
       ↓
───────🔴───────────────────────
   Snapped Point (On the road)
```

---

## 🚦 Design Decisions & Rules

> [!NOTE]
> **Why Backend Snapping?**
> 1. **Zero Client Overhead**: Snapping calculations run on the server once per update. User phones do not have to perform float-projection math.
> 2. **Database Integrity**: The `current_location` stored in the database for the active bus will be the clean, snapped point, benefiting the web admin dashboard and all mobile users simultaneously.
> 3. **Raw History Kept**: We will still save the *raw* unsnapped GPS telemetry in `BusLocationLog` for auditing and historical accuracy.

> [!WARNING]
> **Threshold Rules**:
> If a bus deviates far from its route (e.g., more than **200 meters**), the system will **stop snapping** and report the raw location. This ensures that if the bus takes a genuine detour, the map will show it accurately and the backend will trigger an `OFF_ROUTE` alert.

---

## 🛠️ Proposed Changes

### Django Backend

#### [MODIFY] [views.py](file:///D:/edit26.12.2025-main/Buses_BACK_END-main/bus_tracking/views.py)

1. **Add `_snap_point_to_segment` helper**:
   ```python
   def _snap_point_to_segment(point_lat: float, point_lon: float, 
                              seg_start_lat: float, seg_start_lon: float,
                              seg_end_lat: float, seg_end_lon: float) -> Tuple[float, float, float]:
       """
       Projects GPS point (point_lat, point_lon) onto segment (A -> B).
       Returns: (snapped_lat, snapped_lon, distance_km)
       """
       # Conversions to radians
       p_lat, p_lon = math.radians(point_lat), math.radians(point_lon)
       a_lat, a_lon = math.radians(seg_start_lat), math.radians(seg_start_lon)
       b_lat, b_lon = math.radians(seg_end_lat), math.radians(seg_end_lon)
       
       ab_lat = b_lat - a_lat
       ab_lon = b_lon - a_lon
       ap_lat = p_lat - a_lat
       ap_lon = p_lon - a_lon
       
       ab_sq = ab_lat * ab_lat + ab_lon * ab_lon
       if ab_sq == 0:
           dist = haversine(point_lat, point_lon, seg_start_lat, seg_start_lon)
           return seg_start_lat, seg_start_lon, dist
           
       t = max(0, min(1, (ap_lat * ab_lat + ap_lon * ab_lon) / ab_sq))
       
       closest_lat = math.degrees(a_lat + t * ab_lat)
       closest_lon = math.degrees(a_lon + t * ab_lon)
       
       dist = haversine(point_lat, point_lon, closest_lat, closest_lon)
       return closest_lat, closest_lon, dist
   ```

2. **Update `update_location` in `BusViewSet`**:
   - Retrieve ordered stops for `bus.bus_line`.
   - If stops exist, use `_find_bus_position_on_route` to find the nearest segment.
   - Use `_snap_point_to_segment` on that segment.
   - If the resulting distance is `< 0.2 km` (200m), set the bus's `current_location` to the projected `(snapped_lat, snapped_lon)`.
   - If the distance is `≥ 0.2 km`, trigger an `OFF_ROUTE` Alert and keep raw coordinates.
   - Save the *raw* (unsnapped) coordinates in `BusLocationLog` (historical audit trail).
   - Broadcast the snapped coordinates via WebSockets.

---

## 🧪 Verification Plan

### Automated Verification
* Run a python shell test simulation:
  - Mock a bus on a route with coordinates.
  - Submit coordinates that are 30 meters off the road.
  - Verify that the API responds with snapped coordinates.
  - Verify that the database `Location` is set to the snapped coordinates.
  - Verify that the `BusLocationLog` contains the raw coordinates.

### Manual Verification
* Start the backend and driver/user apps locally.
* Move the driver app coordinates slightly off-route and watch the user app's bus icon stay snapped on the road line.
