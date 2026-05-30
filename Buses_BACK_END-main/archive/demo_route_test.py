"""Demo: move one bus along a single line multiple times."""

import os
import argparse
import time
import math
import django
import requests

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'BusTrackingSystem.settings')
django.setup()

from bus_tracking.models import Bus, BusLine, BusLineStop, Location, Driver, DriverAccessKey


def _build_api_url(api_base, bus_id):
    base = (api_base or '').rstrip('/')
    return f"{base}/api/buses/{bus_id}/update-location/"


def find_line_with_stops(line_id=None, line_name=None, min_stops=3):
    if line_id:
        line = BusLine.objects.filter(route_id=line_id).first()
        if line:
            stops = list(
                BusLineStop.objects.filter(bus_line=line)
                .select_related('bus_stop__location')
                .order_by('order')
            )
            coords = _extract_stop_coords(stops)
            return line, coords

    if line_name:
        line = BusLine.objects.filter(route_name__icontains=line_name).first()
        if line:
            stops = list(
                BusLineStop.objects.filter(bus_line=line)
                .select_related('bus_stop__location')
                .order_by('order')
            )
            coords = _extract_stop_coords(stops)
            return line, coords

    for line in BusLine.objects.all().order_by('route_id'):
        stops = list(
            BusLineStop.objects.filter(bus_line=line)
            .select_related('bus_stop__location')
            .order_by('order')
        )
        coords = _extract_stop_coords(stops)
        if len(coords) >= min_stops:
            return line, coords

    return None, []


def _extract_stop_coords(stops):
    coords = []
    for stop in stops:
        location = stop.bus_stop.location if stop.bus_stop else None
        if location:
            coords.append({
                'name': stop.bus_stop.stop_name,
                'lat': float(location.latitude),
                'lng': float(location.longitude),
            })
    return coords


def get_or_create_bus(line, first_stop, license_plate):
    bus = Bus.objects.filter(license_plate=license_plate).first()
    if not bus:
        location = Location.objects.create(latitude=first_stop['lat'], longitude=first_stop['lng'])
        bus = Bus.objects.create(
            license_plate=license_plate,
            bus_line=line,
            current_location=location,
        )
    else:
        if bus.bus_line != line:
            bus.bus_line = line
            bus.save(update_fields=['bus_line'])
    return bus


def ensure_driver_token(bus):
    driver = Driver.objects.filter(assigned_bus=bus).first()
    if not driver:
        driver = Driver.objects.create(
            driver_name='Demo Driver',
            phone_number='0000000000',
            assigned_bus=bus,
            is_active=True,
        )

    access_key = getattr(driver, 'access_key', None)
    if not access_key:
        access_key = DriverAccessKey.issue_for_driver(driver)

    token = access_key.issue_token()
    return token, driver


def interpolate(start_lat, start_lng, end_lat, end_lng, progress):
    lat = start_lat + (end_lat - start_lat) * progress
    lng = start_lng + (end_lng - start_lng) * progress
    return lat, lng


def update_bus_location(api_base, bus_id, lat, lng, speed, token):
    url = _build_api_url(api_base, bus_id)
    payload = {
        'latitude': lat,
        'longitude': lng,
        'speed': speed,
    }
    headers = {
        'Content-Type': 'application/json',
        'X-Device-Id': 'DEMO-DEVICE-1234',
    }
    if token:
        headers['Authorization'] = f'Token {token}'

    response = requests.post(url, json=payload, headers=headers, timeout=5)
    return response.status_code in (200, 201)


def run_route(line, stops, bus, token, loops, segments, delay, speed, api_base):
    print("=" * 60)
    print(f"Line: {line.route_name} (ID: {line.route_id})")
    print(f"Stops: {len(stops)} | Bus: {bus.license_plate} (ID: {bus.bus_id})")
    print(f"Loops: {loops} | Segments: {segments} | Delay: {delay}s | Speed: {speed} km/h")
    print("=" * 60)

    for loop_index in range(loops):
        print(f"Loop {loop_index + 1}/{loops}")
        for i in range(len(stops)):
            start = stops[i]
            end = stops[(i + 1) % len(stops)]
            for step in range(segments + 1):
                progress = step / segments if segments else 1
                lat, lng = interpolate(start['lat'], start['lng'], end['lat'], end['lng'], progress)
                ok = update_bus_location(api_base, bus.bus_id, lat, lng, speed, token)
                status = 'OK' if ok else 'FAIL'
                print(f"  {status}: {start['name']} -> {end['name']} ({progress:.0%})")
                time.sleep(delay)
        print("Loop complete")


def main():
    parser = argparse.ArgumentParser(description='Single bus route demo')
    parser.add_argument('--line-id', type=int, default=None)
    parser.add_argument('--line-name', type=str, default=None)
    parser.add_argument('--license-plate', type=str, default='DEMO-ROUTE-1')
    parser.add_argument('--loops', type=int, default=2)
    parser.add_argument('--segments', type=int, default=2)
    parser.add_argument('--delay', type=float, default=1.0)
    parser.add_argument('--speed', type=float, default=30.0)
    parser.add_argument('--api-base', type=str, default=os.environ.get('BUS_API_BASE', 'http://127.0.0.1:8000'))
    args = parser.parse_args()

    line, stops = find_line_with_stops(args.line_id, args.line_name)
    if not line or len(stops) < 2:
        print('No line with stops found. Provide --line-id or --line-name.')
        return

    bus = get_or_create_bus(line, stops[0], args.license_plate)
    token, _driver = ensure_driver_token(bus)

    run_route(
        line,
        stops,
        bus,
        token,
        loops=args.loops,
        segments=args.segments,
        delay=args.delay,
        speed=args.speed,
        api_base=args.api_base,
    )


if __name__ == '__main__':
    main()
