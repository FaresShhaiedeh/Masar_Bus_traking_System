"""
ديمو لحركة باص على خط الدائري الشمالي
يحرك الباص تلقائيا بين المواقف مع حساب ETA واقعي
"""

import os
import argparse
import django
import time
import requests
from datetime import datetime
import math

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'BusTrackingSystem.settings')
django.setup()

from bus_tracking.models import Bus, BusLine, BusLineStop, Location


def _bus_has_field(field_name):
    return any(field.name == field_name for field in Bus._meta.fields)


def get_line_stops(line_name="دائري شمالي", line_id=None, max_stops=10):
    """Get ordered stops for a line"""
    try:
        line = None
        if line_id:
            line = BusLine.objects.filter(route_id=line_id).first()

        if not line and line_name:
            line = BusLine.objects.filter(route_name__icontains=line_name).first()
            if not line:
                first_token = line_name.split()[0]
                line = BusLine.objects.filter(route_name__icontains=first_token).first()

        if not line:
            print(f"❌ Line '{line_name}' not found")
            return None, []

        print(f"✅ Found line: {line.route_name} (ID: {line.route_id})")

        stops = BusLineStop.objects.filter(bus_line=line).select_related('bus_stop__location').order_by('order')
        stop_list = []

        for ls in stops:
            location = ls.bus_stop.location if ls.bus_stop else None
            if location:
                stop_list.append({
                    'name': ls.bus_stop.stop_name,
                    'lat': float(location.latitude),
                    'lng': float(location.longitude),
                    'order': ls.order
                })

        print(f"✅ Found {len(stop_list)} stops")

        if max_stops and len(stop_list) > max_stops:
            stop_list = stop_list[:max_stops]
            print(f"📌 Limited to {len(stop_list)} stops for demo")

        return line, stop_list
    except Exception as e:
        print(f"❌ Error: {e}")
        return None, []


def find_first_line_with_stops(max_stops=10):
    for line in BusLine.objects.all().order_by('route_id'):
        stops = BusLineStop.objects.filter(bus_line=line).select_related('bus_stop__location').order_by('order')
        stop_list = []

        for ls in stops:
            location = ls.bus_stop.location if ls.bus_stop else None
            if location:
                stop_list.append({
                    'name': ls.bus_stop.stop_name,
                    'lat': float(location.latitude),
                    'lng': float(location.longitude),
                    'order': ls.order
                })

        if stop_list:
            if max_stops and len(stop_list) > max_stops:
                stop_list = stop_list[:max_stops]
            return line, stop_list

    return None, []


def get_or_create_demo_bus(line, license_plate="1234"):
    """Get or create a demo bus with specific license plate"""
    try:
        bus = Bus.objects.filter(license_plate=license_plate).first()

        if not bus:
            print(f"🚌 Creating demo bus: {license_plate}...")
            location = Location.objects.create(
                latitude=35.5236,
                longitude=35.7917
            )
            bus_kwargs = {
                'license_plate': license_plate,
                'bus_line': line,
                'current_location': location,
            }
            if _bus_has_field('is_active'):
                bus_kwargs['is_active'] = True
            bus = Bus.objects.create(**bus_kwargs)
            print(f"✅ Created bus: {bus.license_plate}")
        else:
            print(f"✅ Using existing bus: {bus.license_plate} (ID: {bus.bus_id})")
            if bus.bus_line != line:
                bus.bus_line = line
            if _bus_has_field('is_active'):
                bus.is_active = True
            bus.save()

        return bus
    except Exception as e:
        print(f"❌ Error creating bus: {e}")
        return None


def calculate_distance(lat1, lon1, lat2, lon2):
    """Calculate distance between two points in meters"""
    R = 6371000  # Earth radius in meters
    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    delta_phi = math.radians(lat2 - lat1)
    delta_lambda = math.radians(lon2 - lon1)

    a = math.sin(delta_phi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(delta_lambda / 2) ** 2
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))

    return R * c


def interpolate_position(start_lat, start_lng, end_lat, end_lng, progress):
    """Interpolate position between two points"""
    lat = start_lat + (end_lat - start_lat) * progress
    lng = start_lng + (end_lng - start_lng) * progress
    return lat, lng


def get_driver_token(bus_id):
    """Get driver token for authentication"""
    try:
        from bus_tracking.models import Driver
        driver = Driver.objects.filter(assigned_bus_id=bus_id).first()
        if driver and hasattr(driver, 'access_key') and driver.access_key:
            token = driver.access_key.api_token
            if token:
                return token
        print(f"⚠️ No api_token found for bus {bus_id}, will try without auth")
        return None
    except Exception as e:
        print(f"⚠️ Error getting token: {e}")
        import traceback
        traceback.print_exc()
        return None


def _build_api_url(api_base, bus_id):
    base = (api_base or '').rstrip('/')
    return f"{base}/api/buses/{bus_id}/update-location/"


def update_bus_location(bus, lat, lng, speed, token=None, api_base=None):
    """Send POST request to update bus location (like driver app does)"""
    try:
        api_base = api_base or os.environ.get('BUS_API_BASE', 'http://127.0.0.1:8000')
        api_url = _build_api_url(api_base, bus.bus_id)

        payload = {
            'latitude': lat,
            'longitude': lng,
            'speed': speed,
        }

        headers = {
            'Content-Type': 'application/json',
            'X-Device-Id': 'DEMO-DEVICE-1234',
            'ngrok-skip-browser-warning': '69420',
        }

        if token:
            headers['Authorization'] = f'Token {token}'

        response = requests.post(api_url, json=payload, headers=headers, timeout=5)

        if response.status_code in [200, 201]:
            print(f"   📡 POST Success: Bus {bus.bus_id} at ({lat:.6f}, {lng:.6f}) - Speed: {speed} km/h")
            return True

        print(f"   ❌ POST Failed [{response.status_code}]: {response.text[:200]}")
        return False
    except requests.exceptions.RequestException as e:
        print(f"   ⚠️ Request error: {e}")
        return False
    except Exception as e:
        print(f"   ⚠️ Update error: {e}")
        return False


def run_demo(line, stops, bus, speed_kmh=30, update_interval=2, token=None, api_base=None):
    """Run the demo - move bus through all stops"""
    print(f"\n{'='*60}")
    print(f"🚀 Starting Demo: {line.route_name}")
    print(f"🚌 Bus: {bus.license_plate} (ID: {bus.bus_id})")
    print(f"⚡ Speed: {speed_kmh} km/h")
    print(f"🔄 Update every: {update_interval} seconds")
    print(f"📍 Stops: {len(stops)}")
    print(f"{'='*60}\n")

    print("📋 Route stops:")
    for i, stop in enumerate(stops, 1):
        print(f"   {i}. {stop['name']}")
    print()

    iteration = 0

    try:
        while True:
            iteration += 1
            print(f"\n🔄 Iteration #{iteration} - {datetime.now().strftime('%H:%M:%S')}")

            for i in range(len(stops)):
                current_stop = stops[i]
                next_stop = stops[(i + 1) % len(stops)]

                print(f"\n📍 From: {current_stop['name']}")
                print(f"📍 To:   {next_stop['name']}")

                distance = calculate_distance(
                    current_stop['lat'], current_stop['lng'],
                    next_stop['lat'], next_stop['lng']
                )

                print(f"   Distance: {distance:.0f}m")

                speed_ms = speed_kmh * 1000 / 3600
                time_needed = distance / speed_ms if speed_ms else 0

                num_updates = max(int(time_needed / update_interval), 1)

                print(f"   Updates: {num_updates}")

                for step in range(num_updates + 1):
                    progress = step / num_updates if num_updates > 0 else 1

                    lat, lng = interpolate_position(
                        current_stop['lat'], current_stop['lng'],
                        next_stop['lat'], next_stop['lng'],
                        progress
                    )

                    success = update_bus_location(bus, lat, lng, speed_kmh, token, api_base)

                    if success:
                        print(f"   ✅ Step {step+1}/{num_updates+1} ({progress*100:.0f}%): ({lat:.6f}, {lng:.6f})")
                    else:
                        print("   ❌ Update failed")

                    if step < num_updates:
                        time.sleep(update_interval)

                print(f"   ⏸️  Stopped at {next_stop['name']}")
                time.sleep(update_interval * 2)

            print(f"\n✅ Completed loop #{iteration}")
            print("🔁 Restarting route...\n")
    except KeyboardInterrupt:
        print(f"\n\n{'='*60}")
        print("⏹️  Demo stopped by user")
        print(f"{'='*60}")


def main():
    print("\n" + "=" * 60)
    print("🚌 Bus Movement Demo - Dائري Shamali Line")
    print("=" * 60 + "\n")

    parser = argparse.ArgumentParser(description="Bus movement demo")
    parser.add_argument('--line-id', type=int, default=None, help='Route ID to simulate')
    parser.add_argument('--line-name', type=str, default='دائري شمالي', help='Route name to simulate')
    parser.add_argument('--api-base', type=str, default=os.environ.get('BUS_API_BASE', 'http://127.0.0.1:8000'))
    parser.add_argument('--speed', type=int, default=30, help='Speed in km/h')
    parser.add_argument('--interval', type=int, default=2, help='Update interval in seconds')
    parser.add_argument('--license-plate', type=str, default='1234', help='Demo bus license plate')
    parser.add_argument('--max-stops', type=int, default=10, help='Max stops to simulate')
    args = parser.parse_args()

    line, stops = get_line_stops(args.line_name, args.line_id, args.max_stops)
    if not line or not stops:
        print("⚠️ No stops found for requested line, trying fallback...")
        line, stops = find_first_line_with_stops(args.max_stops)

    if not line or not stops:
        print("❌ Failed to get line data")
        return

    bus = get_or_create_demo_bus(line, license_plate=args.license_plate)
    if not bus:
        print("❌ Failed to create or get bus")
        return

    token = get_driver_token(bus.bus_id)
    if token:
        print(f"✅ Found driver API token: {token[:32]}...")
    else:
        print("⚠️ No API token - requests will fail")
        return

    try:
        run_demo(
            line,
            stops,
            bus,
            speed_kmh=args.speed,
            update_interval=args.interval,
            token=token,
            api_base=args.api_base,
        )
    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()
