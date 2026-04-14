"""
ديمو لحركة باص على خط الدائري الشمالي
يحرك الباص تلقائياً بين المواقف مع حساب ETA واقعي
"""

import os
import sys
import django
import time
import requests
from datetime import datetime
import math

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'BusTrackingSystem.settings')
django.setup()

from bus_tracking.models import Bus, BusLine, BusLineStop, BusStop, Location

def get_line_stops(line_name="دائري شمالي"):
    """Get ordered stops for a line"""
    try:
        line = BusLine.objects.filter(route_name__icontains=line_name.split()[0]).first()
        if not line:
            print(f"❌ Line '{line_name}' not found")
            return None, []
        
        print(f"✅ Found line: {line.route_name} (ID: {line.route_id})")
        
        stops = BusLineStop.objects.filter(bus_line=line).order_by('order')
        stop_list = []
        
        for ls in stops:
            # Get coordinates from BusStop's location
            location = ls.bus_stop.location
            if location:
                stop_list.append({
                    'name': ls.bus_stop.stop_name,
                    'lat': float(location.latitude),
                    'lng': float(location.longitude),
                    'order': ls.order
                })
        
        print(f"✅ Found {len(stop_list)} stops")
        
        # Limit to first 10 stops for demo
        if len(stop_list) > 10:
            stop_list = stop_list[:10]
            print(f"📌 Limited to {len(stop_list)} stops for demo")
        
        return line, stop_list
    except Exception as e:
        print(f"❌ Error: {e}")
        return None, []

def get_or_create_demo_bus(line, license_plate="1234"):
    """Get or create a demo bus with specific license plate"""
    try:
        # Try to find bus by license plate
        bus = Bus.objects.filter(license_plate=license_plate).first()
        
        if not bus:
            # Create new demo bus
            print(f"🚌 Creating demo bus: {license_plate}...")
            location = Location.objects.create(
                latitude=35.5236,
                longitude=35.7917
            )
            bus = Bus.objects.create(
                license_plate=license_plate,
                bus_line=line,
                current_location=location,
                is_active=True
            )
            print(f"✅ Created bus: {bus.license_plate}")
        else:
            print(f"✅ Using existing bus: {bus.license_plate} (ID: {bus.bus_id})")
            # Update bus line if needed
            if bus.bus_line != line:
                bus.bus_line = line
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
    
    a = math.sin(delta_phi/2)**2 + math.cos(phi1) * math.cos(phi2) * math.sin(delta_lambda/2)**2
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1-a))
    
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
        # Find driver by assigned_bus
        driver = Driver.objects.filter(assigned_bus_id=bus_id).first()
        if driver:
            # Get api_token from DriverAccessKey
            if hasattr(driver, 'access_key') and driver.access_key:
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

def update_bus_location(bus, lat, lng, speed, token=None):
    """Send POST request to update bus location (like driver app does)"""
    try:
        # API endpoint - use ngrok URL so requests go through ngrok
        api_url = f"https://phenological-uncomplemented-jonie.ngrok-free.dev/api/buses/{bus.bus_id}/update-location/"
        
        # Payload
        payload = {
            'latitude': lat,
            'longitude': lng,
            'speed': speed,
        }
        
        # Headers - include device ID, token, and ngrok header
        headers = {
            'Content-Type': 'application/json',
            'X-Device-Id': 'DEMO-DEVICE-1234',  # Required by API
            'ngrok-skip-browser-warning': '69420',  # Skip ngrok browser warning
        }
        
        # Add token if available
        if token:
            headers['Authorization'] = f'Token {token}'
        
        # Send POST request
        response = requests.post(api_url, json=payload, headers=headers, timeout=5)
        
        if response.status_code in [200, 201]:
            print(f"   📡 POST Success: Bus {bus.bus_id} at ({lat:.6f}, {lng:.6f}) - Speed: {speed} km/h")
            return True
        else:
            print(f"   ❌ POST Failed [{response.status_code}]: {response.text[:200]}")
            return False
            
    except requests.exceptions.RequestException as e:
        print(f"   ⚠️ Request error: {e}")
        return False
    except Exception as e:
        print(f"   ⚠️ Update error: {e}")
        return False

def run_demo(line, stops, bus, speed_kmh=30, update_interval=2, token=None):
    """Run the demo - move bus through all stops"""
    print(f"\n{'='*60}")
    print(f"🚀 Starting Demo: {line.route_name}")
    print(f"🚌 Bus: {bus.license_plate} (ID: {bus.bus_id})")
    print(f"⚡ Speed: {speed_kmh} km/h")
    print(f"🔄 Update every: {update_interval} seconds")
    print(f"📍 Stops: {len(stops)}")
    print(f"{'='*60}\n")
    
    # Print all stops
    print("📋 Route stops:")
    for i, stop in enumerate(stops, 1):
        print(f"   {i}. {stop['name']}")
    print()
    
    iteration = 0
    
    try:
        while True:
            iteration += 1
            print(f"\n🔄 Iteration #{iteration} - {datetime.now().strftime('%H:%M:%S')}")
            
            # Move through all stops
            for i in range(len(stops)):
                current_stop = stops[i]
                next_stop = stops[(i + 1) % len(stops)]
                
                print(f"\n📍 From: {current_stop['name']}")
                print(f"📍 To:   {next_stop['name']}")
                
                # Calculate distance
                distance = calculate_distance(
                    current_stop['lat'], current_stop['lng'],
                    next_stop['lat'], next_stop['lng']
                )
                
                print(f"   Distance: {distance:.0f}m")
                
                # Calculate time needed (in seconds)
                speed_ms = speed_kmh * 1000 / 3600  # Convert to m/s
                time_needed = distance / speed_ms
                
                # Number of updates for this segment
                num_updates = max(int(time_needed / update_interval), 1)
                
                print(f"   Updates: {num_updates}")
                
                # Move incrementally
                for step in range(num_updates + 1):
                    progress = step / num_updates if num_updates > 0 else 1
                    
                    lat, lng = interpolate_position(
                        current_stop['lat'], current_stop['lng'],
                        next_stop['lat'], next_stop['lng'],
                        progress
                    )
                    
                    # Update location
                    success = update_bus_location(bus, lat, lng, speed_kmh, token)
                    
                    if success:
                        print(f"   ✅ Step {step+1}/{num_updates+1} ({progress*100:.0f}%): ({lat:.6f}, {lng:.6f})")
                    else:
                        print(f"   ❌ Update failed")
                    
                    if step < num_updates:
                        time.sleep(update_interval)
                
                # Small pause at stop
                print(f"   ⏸️  Stopped at {next_stop['name']}")
                time.sleep(update_interval * 2)
            
            print(f"\n✅ Completed loop #{iteration}")
            print(f"🔁 Restarting route...\n")
            
    except KeyboardInterrupt:
        print(f"\n\n{'='*60}")
        print("⏹️  Demo stopped by user")
        print(f"{'='*60}")

def main():
    print("\n" + "="*60)
    print("🚌 Bus Movement Demo - Dائري Shamali Line")
    print("="*60 + "\n")
    
    # Get line and stops
    line, stops = get_line_stops("دائري شمالي")
    if not line or not stops:
        print("❌ Failed to get line data")
        return
    
    # Get or create bus with license plate 1234
    bus = get_or_create_demo_bus(line, license_plate="1234")
    if not bus:
        print("❌ Failed to get bus")
        return
    
    # Get driver API token
    token = get_driver_token(bus.bus_id)
    if token:
        print(f"✅ Found driver API token: {token[:32]}...")
    else:
        print("⚠️ No API token - requests will fail")
        return
    
    # Run demo
    try:
        run_demo(line, stops, bus, speed_kmh=35, update_interval=3, token=token)
    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()
