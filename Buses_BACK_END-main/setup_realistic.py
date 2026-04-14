import random
from bus_tracking.models import Bus, BusLine, BusStop, Location, BusLineStop, BusLocationLog
from django.utils import timezone

print("=" * 50)
print("REALISTIC SETUP - Buses with GPS locations")
print("=" * 50)

# Step 1: Create bus lines
print("\n1. Creating bus lines...")
line_names = [
    "Zera3a - Green Project",
    "Zera3a - South Raml", 
    "University - Corniche",
    "Qardaha - Lattakia",
    "Kasab - Lattakia"
]

lines = []
for name in line_names:
    line, created = BusLine.objects.get_or_create(
        route_name=name,
        defaults={'route_description': f'Line {name}'}
    )
    lines.append(line)
    print(f"  [{line.route_id}] {name}")

print(f"Total lines: {len(lines)}")

# Step 2: Create bus stops with real Lattakia coordinates
print("\n2. Creating bus stops...")
stop_data = [
    ("Zera3a Station", 35.5265, 35.7925),
    ("University Gate", 35.5210, 35.7840),
    ("Corniche Center", 35.5180, 35.7810),
    ("South Raml", 35.5150, 35.7795),
    ("Green Project", 35.5240, 35.7880),
    ("Salibia", 35.5200, 35.7850),
    ("Highway Junction", 35.5280, 35.7910),
    ("Borj Islam", 35.5220, 35.7865),
    ("Barout", 35.5190, 35.7825),
    ("Hanadi", 35.5170, 35.7800)
]

stops = []
for name, lat, lon in stop_data:
    location = Location.objects.create(latitude=lat, longitude=lon)
    stop, created = BusStop.objects.get_or_create(
        stop_name=name,
        defaults={'location': location}
    )
    stops.append(stop)
    print(f"  {name} ({lat}, {lon})")

print(f"Total stops: {len(stops)}")

# Step 3: Link stops to lines
print("\n3. Linking stops to lines...")
for line in lines:
    BusLineStop.objects.filter(bus_line=line).delete()
    
    line_stops = random.sample(stops, min(6, len(stops)))
    for order, stop in enumerate(line_stops, 1):
        BusLineStop.objects.create(
            bus_line=line,
            bus_stop=stop,
            order=order,
            estimated_minutes_from_start=order * 5
        )
    print(f"  {line.route_name}: {len(line_stops)} stops")

# Step 4: Create 50 buses with GPS locations
print("\n4. Creating 50 buses with GPS locations...")
Bus.objects.all().delete()

buses_created = 0
for i in range(1, 51):
    plate = f"LAT{random.randint(10000, 99999)}"
    line = random.choice(lines)
    
    # Get random stop from this line
    line_stops = BusLineStop.objects.filter(bus_line=line)
    if line_stops.exists():
        random_stop = random.choice(line_stops).bus_stop
        
        # Create GPS location near the stop (±0.002 degrees ~ 200m)
        stop_loc = random_stop.location
        bus_lat = stop_loc.latitude + random.uniform(-0.002, 0.002)
        bus_lon = stop_loc.longitude + random.uniform(-0.002, 0.002)
        
        # Create location for bus
        bus_location = Location.objects.create(latitude=bus_lat, longitude=bus_lon)
        
        # Create bus
        bus = Bus.objects.create(
            license_plate=plate,
            bus_line=line,
            current_location=bus_location
        )
        
        # Create location log (so bus appears as "active")
        BusLocationLog.objects.create(
            bus=bus,
            location=bus_location,
            speed=random.uniform(20, 50),
            timestamp=timezone.now()
        )
        
        buses_created += 1
        if i % 10 == 0:
            print(f"  Created {i} buses...")

print(f"Total buses created: {buses_created}")

# Step 5: Final status
print("\n" + "=" * 50)
print("FINAL STATUS:")
print("=" * 50)

active_buses = Bus.objects.filter(bus_line__isnull=False).count()
buses_with_gps = Bus.objects.filter(current_location__isnull=False).count()
recent_logs = BusLocationLog.objects.count()

print(f"Bus Lines: {BusLine.objects.count()}")
print(f"Bus Stops: {BusStop.objects.count()}")
print(f"Total Buses: {Bus.objects.count()}")
print(f"Active Buses (with lines): {active_buses}")
print(f"Buses with GPS: {buses_with_gps}")
print(f"Location Logs: {recent_logs}")
print("=" * 50)

if active_buses > 0:
    print("\nSUCCESS! Test APIs:")
    print("1. All buses:")
    print("   http://localhost:8000/api/buses/")
    print("2. Active buses only:")
    print("   http://localhost:8000/api/buses/?bus_line__isnull=False")
    print("3. Bus lines:")
    print("   http://localhost:8000/api/bus-lines/")
    print("4. Recently active buses:")
    print("   http://localhost:8000/api/buses/active/active-buses/")
else:
    print("\nERROR: No active buses created!")

print("=" * 50)
