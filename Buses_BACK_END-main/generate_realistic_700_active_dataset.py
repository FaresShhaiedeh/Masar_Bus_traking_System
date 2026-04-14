"""
Generate a realistic synthetic dataset for Latakia operations:
- 30 bus lines
- 400 bus stops with plausible coordinates
- 700 active buses distributed across the 30 lines

Run:
  python generate_realistic_700_active_dataset.py
or:
  python manage.py shell < generate_realistic_700_active_dataset.py
"""

import math
import os
import random
from datetime import timedelta

import django
from django.db import transaction
from django.utils import timezone

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "BusTrackingSystem.settings")
django.setup()

from bus_tracking.models import Bus, BusLine, BusLineStop, BusLocationLog, BusStop, Location


RNG = random.Random(20260414)

TARGET_LINES = 30
TARGET_STOPS = 400
TARGET_ACTIVE_BUSES = 700

BUS_PLATE_PREFIX = "LKA-26-"
BUS_QR_PREFIX = "LKA26QR"

CITY_BOUNDS = {
    "min_lat": 35.4900,
    "max_lat": 35.5600,
    "min_lon": 35.7450,
    "max_lon": 35.8300,
}

AREA_CENTERS = {
    "الزراعة": (35.5270, 35.7885),
    "المشروع الأخضر": (35.5310, 35.7810),
    "الرمل الجنوبي": (35.5158, 35.7795),
    "الرمل الشمالي": (35.5225, 35.7838),
    "الصليبة": (35.5217, 35.7878),
    "الكورنيش الجنوبي": (35.5168, 35.7812),
    "الكورنيش الشمالي": (35.5244, 35.7829),
    "الشيخ ضاهر": (35.5208, 35.7888),
    "ساحة اليمن": (35.5196, 35.7865),
    "المدينة الرياضية": (35.5348, 35.7942),
    "جامعة تشرين": (35.5252, 35.7768),
    "المشفى الوطني": (35.5220, 35.7902),
    "الأوقاف": (35.5179, 35.7900),
    "بسنادا": (35.5480, 35.8085),
    "سقوبين": (35.5390, 35.8030),
    "الهنادي": (35.5231, 35.7745),
    "الباروت": (35.5203, 35.7820),
    "الزقزقية": (35.5332, 35.7995),
    "الأميركان": (35.5278, 35.7970),
    "الضاحية": (35.5373, 35.8078),
}

LANDMARKS = [
    "دوار",
    "ساحة",
    "مشفى",
    "جامعة",
    "كلية",
    "مدرسة",
    "جامع",
    "سوق",
    "مركز بريد",
    "حديقة",
    "مجمع",
    "بوليفارد",
    "مرفأ",
    "كراج",
    "معهد",
]

PLACE_NAMES = [
    "الكورنيش",
    "المدينة",
    "الجامعة",
    "الشاطئ",
    "الأندلس",
    "الأمل",
    "النهضة",
    "الحرية",
    "اليرموك",
    "التعاون",
    "الفارابي",
    "ابن سينا",
    "الباسل",
    "الاستقلال",
    "التحرير",
    "المتنبي",
    "الرئيسي",
    "المركزي",
    "القديم",
    "الجديد",
]

ROUTE_PAIRS = [
    ("الزراعة", "الكورنيش الجنوبي"),
    ("الزراعة", "الرمل الجنوبي"),
    ("الزراعة", "الرمل الشمالي"),
    ("الزراعة", "الصليبة"),
    ("جامعة تشرين", "الكورنيش الشمالي"),
    ("جامعة تشرين", "الشيخ ضاهر"),
    ("المشروع الأخضر", "الرمل الجنوبي"),
    ("المشروع الأخضر", "المشفى الوطني"),
    ("المدينة الرياضية", "الكورنيش الشمالي"),
    ("المدينة الرياضية", "الزراعة"),
    ("الأوقاف", "الكورنيش الجنوبي"),
    ("الأوقاف", "الزراعة"),
    ("الباروت", "الصليبة"),
    ("الهنادي", "الزراعة"),
    ("الزقزقية", "المشروع الأخضر"),
    ("الأميركان", "المدينة الرياضية"),
    ("سقوبين", "الزراعة"),
    ("سقوبين", "الكورنيش الشمالي"),
    ("بسنادا", "المدينة الرياضية"),
    ("بسنادا", "الزراعة"),
    ("الضاحية", "الزراعة"),
    ("الضاحية", "الكورنيش الشمالي"),
    ("ساحة اليمن", "الشيخ ضاهر"),
    ("ساحة اليمن", "الأوقاف"),
    ("المشفى الوطني", "الكورنيش الجنوبي"),
    ("المشفى الوطني", "الرمل الشمالي"),
    ("الشيخ ضاهر", "الكورنيش الشمالي"),
    ("الشيخ ضاهر", "الرمل الجنوبي"),
    ("الزراعة", "المرفأ"),
    ("جامعة تشرين", "المرفأ"),
]

# Add virtual center for the port to keep names realistic and geometry valid.
AREA_CENTERS["المرفأ"] = (35.5306, 35.7702)


def clamp(value, low, high):
    return max(low, min(high, value))


def jitter_coordinates(lat, lon, meters):
    """Apply random jitter in meters around a coordinate and clamp to city bounds."""
    lat_deg = meters / 111_320.0
    lon_scale = max(math.cos(math.radians(lat)), 0.2)
    lon_deg = meters / (111_320.0 * lon_scale)

    j_lat = lat + RNG.gauss(0, lat_deg)
    j_lon = lon + RNG.gauss(0, lon_deg)

    return (
        clamp(j_lat, CITY_BOUNDS["min_lat"], CITY_BOUNDS["max_lat"]),
        clamp(j_lon, CITY_BOUNDS["min_lon"], CITY_BOUNDS["max_lon"]),
    )


def projection_t_and_distance(point_lat, point_lon, start_lat, start_lon, end_lat, end_lon):
    """Return projection t and distance to segment in degrees (planar approximation)."""
    dx = end_lon - start_lon
    dy = end_lat - start_lat
    length_sq = dx * dx + dy * dy

    if length_sq == 0:
        dist = math.hypot(point_lon - start_lon, point_lat - start_lat)
        return 0.0, dist

    t_raw = ((point_lon - start_lon) * dx + (point_lat - start_lat) * dy) / length_sq
    t = clamp(t_raw, 0.0, 1.0)

    proj_lon = start_lon + t * dx
    proj_lat = start_lat + t * dy
    dist = math.hypot(point_lon - proj_lon, point_lat - proj_lat)
    return t_raw, dist


def allocate_buses_per_line(num_lines, total_buses):
    """Weighted allocation to keep central lines denser and preserve exact total."""
    weights = []
    for idx in range(num_lines):
        if idx < 6:
            weights.append(1.8)
        elif idx < 18:
            weights.append(1.2)
        else:
            weights.append(0.8)

    weight_sum = sum(weights)
    raw = [(w / weight_sum) * total_buses for w in weights]
    base = [int(x) for x in raw]
    remainder = total_buses - sum(base)

    fractions = sorted(
        [(raw[i] - base[i], i) for i in range(num_lines)],
        key=lambda x: x[0],
        reverse=True,
    )

    for k in range(remainder):
        _, i = fractions[k]
        base[i] += 1

    return base


@transaction.atomic
def main():
    print("=" * 70)
    print("Generating realistic Latakia dataset (30 lines, 400 stops, 700 active buses)")
    print("=" * 70)

    if len(ROUTE_PAIRS) != TARGET_LINES:
        raise RuntimeError(f"Expected {TARGET_LINES} route pairs, got {len(ROUTE_PAIRS)}")

    # 1) Prepare/create 400 realistic stops
    print("\n1) Preparing 400 realistic stops...")
    area_names = list(AREA_CENTERS.keys())
    stops = []

    for i in range(TARGET_STOPS):
        area = area_names[i % len(area_names)]
        center_lat, center_lon = AREA_CENTERS[area]
        landmark = LANDMARKS[(i * 7) % len(LANDMARKS)]
        place = PLACE_NAMES[(i * 11) % len(PLACE_NAMES)]
        stop_name = f"محطة {area} - {landmark} {place} {i + 1:03d}"

        lat, lon = jitter_coordinates(center_lat, center_lon, meters=RNG.uniform(60, 600))
        location = Location.objects.create(latitude=round(lat, 6), longitude=round(lon, 6))

        stop, created = BusStop.objects.get_or_create(
            stop_name=stop_name,
            defaults={"location": location},
        )
        if not created:
            stop.location = location
            stop.save(update_fields=["location"])
        stops.append(stop)

    print(f"   Created/updated stops: {len(stops)}")

    # 2) Create/update 30 lines and assign ordered realistic stops per line
    print("\n2) Creating 30 lines and linking ordered stops...")
    lines = []

    for idx, (start_area, end_area) in enumerate(ROUTE_PAIRS, start=1):
        route_name = f"خط {idx:02d} {start_area} - {end_area}"
        route_desc = f"[DATASET_2026] خط خدمي بين {start_area} و{end_area}"

        line, _ = BusLine.objects.get_or_create(
            route_name=route_name,
            defaults={"route_description": route_desc},
        )
        if line.route_description != route_desc:
            line.route_description = route_desc
            line.save(update_fields=["route_description"])

        BusLineStop.objects.filter(bus_line=line).delete()

        start_lat, start_lon = AREA_CENTERS[start_area]
        end_lat, end_lon = AREA_CENTERS[end_area]

        scored = []
        for stop in stops:
            loc = stop.location
            if not loc:
                continue
            t_raw, dist = projection_t_and_distance(
                loc.latitude,
                loc.longitude,
                start_lat,
                start_lon,
                end_lat,
                end_lon,
            )
            if -0.25 <= t_raw <= 1.25:
                scored.append((dist, t_raw, stop))

        scored.sort(key=lambda x: (x[0], abs(x[1] - 0.5)))
        corridor = [item for item in scored if item[0] <= 0.012]
        if len(corridor) < 12:
            corridor = scored[:120]

        corridor.sort(key=lambda x: x[1])
        target_count = RNG.randint(11, 15)

        if len(corridor) <= target_count:
            chosen = [x[2] for x in corridor]
        else:
            step = (len(corridor) - 1) / (target_count - 1)
            chosen = []
            used_ids = set()
            for i in range(target_count):
                stop = corridor[int(round(i * step))][2]
                if stop.stop_id not in used_ids:
                    chosen.append(stop)
                    used_ids.add(stop.stop_id)

            if len(chosen) < target_count:
                for _, _, stop in corridor:
                    if stop.stop_id in used_ids:
                        continue
                    chosen.append(stop)
                    used_ids.add(stop.stop_id)
                    if len(chosen) == target_count:
                        break

        cumulative_minutes = 0
        last_order = len(chosen)
        for order, stop in enumerate(chosen, start=1):
            if order > 1:
                cumulative_minutes += RNG.randint(3, 6)

            BusLineStop.objects.create(
                bus_line=line,
                bus_stop=stop,
                order=order,
                estimated_minutes_from_start=cumulative_minutes,
                is_major_stop=(order == 1 or order == last_order or order % 4 == 0),
            )

        lines.append(line)
        print(f"   {route_name}: {len(chosen)} stops")

    # 3) Recreate generated buses (prefix-based) and make them active
    print("\n3) Creating 700 active buses with fresh GPS logs...")
    old_buses_qs = Bus.objects.filter(license_plate__startswith=BUS_PLATE_PREFIX)
    old_count = old_buses_qs.count()
    if old_count:
        old_buses_qs.delete()
        print(f"   Removed previous generated buses: {old_count}")

    per_line_counts = allocate_buses_per_line(len(lines), TARGET_ACTIVE_BUSES)
    bus_seq = 1

    for line_idx, line in enumerate(lines):
        line_stops = list(
            BusLineStop.objects.filter(bus_line=line)
            .select_related("bus_stop__location")
            .order_by("order")
        )
        if not line_stops:
            continue

        count_for_line = per_line_counts[line_idx]
        for _ in range(count_for_line):
            anchor = RNG.choice(line_stops).bus_stop.location
            lat, lon = jitter_coordinates(anchor.latitude, anchor.longitude, meters=RNG.uniform(20, 220))
            location = Location.objects.create(latitude=round(lat, 6), longitude=round(lon, 6))

            license_plate = f"{BUS_PLATE_PREFIX}{bus_seq:04d}"
            qr_value = f"{BUS_QR_PREFIX}{bus_seq:04d}"

            bus = Bus.objects.create(
                license_plate=license_plate,
                qr_code_value=qr_value,
                bus_line=line,
                current_location=location,
            )

            BusLocationLog.objects.create(
                bus=bus,
                location=location,
                speed=round(RNG.uniform(14.0, 48.0), 1),
            )

            bus_seq += 1

    # 4) Validation summary
    print("\n4) Validating generated data...")
    time_threshold = timezone.now() - timedelta(minutes=5)

    generated_lines = BusLine.objects.filter(route_name__startswith="خط ")
    generated_buses = Bus.objects.filter(license_plate__startswith=BUS_PLATE_PREFIX)
    generated_active = BusLocationLog.objects.filter(
        bus__license_plate__startswith=BUS_PLATE_PREFIX,
        timestamp__gte=time_threshold,
    ).values_list("bus_id", flat=True).distinct().count()

    # Stop names are deterministic; this checks exactly the intended generated batch size.
    generated_stops = BusStop.objects.filter(stop_name__startswith="محطة ").count()

    print("\n" + "=" * 70)
    print("Dataset generation completed")
    print("=" * 70)
    print(f"Lines available with 'خط ' prefix: {generated_lines.count()}")
    print(f"Stops available with 'محطة ' prefix: {generated_stops}")
    print(f"Generated buses ({BUS_PLATE_PREFIX}*): {generated_buses.count()}")
    print(f"Generated active buses in last 5 min: {generated_active}")

    if generated_buses.count() != TARGET_ACTIVE_BUSES or generated_active != TARGET_ACTIVE_BUSES:
        raise RuntimeError(
            "Validation failed: generated bus count or active bus count is not exactly 700."
        )

    print("\nAll checks passed: 700 buses are active and distributed across 30 lines.")


if __name__ == "__main__":
    main()