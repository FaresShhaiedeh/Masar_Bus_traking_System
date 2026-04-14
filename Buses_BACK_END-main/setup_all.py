import random
from bus_tracking.models import Bus, BusLine, BusStop, Location, Driver, DriverAccessKey, BusLineStop

print("=" * 50)
print("COMPLETE SETUP - Creating all data")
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
    status = "Created" if created else "Exists"
    print(f"  [{status}] {name}")

print(f"Total lines: {BusLine.objects.count()}")

# Step 2: Create bus stops
print("\n2. Creating bus stops...")
stop_names = [
    "Zera3a Station", "University", "Corniche", "South Raml", "Green Project",
    "Salibia", "Highway", "Borj Islam", "Barout", "Hanadi"
]

stops = []
LAT_BASE = 35.520
LON_BASE = 35.785

for name in stop_names:
    lat = LAT_BASE + random.uniform(-0.02, 0.02)
    lon = LON_BASE + random.uniform(-0.02, 0.02)
    
    location = Location.objects.create(latitude=lat, longitude=lon)
    stop, created = BusStop.objects.get_or_create(
        stop_name=name,
        defaults={'location': location}
    )
    stops.append(stop)
    status = "Created" if created else "Exists"
    print(f"  [{status}] {name}")

print(f"Total stops: {BusStop.objects.count()}")

# Step 3: Link stops to lines
print("\n3. Linking stops to lines...")
for line in lines:
    # Delete existing links
    BusLineStop.objects.filter(bus_line=line).delete()
    
    # Add 5-7 random stops to each line
    line_stops = random.sample(stops, min(7, len(stops)))
    for order, stop in enumerate(line_stops, 1):
        BusLineStop.objects.create(
            bus_line=line,
            bus_stop=stop,
            order=order,
            estimated_minutes_from_start=order * 5
        )
    print(f"  {line.route_name}: {len(line_stops)} stops")

# Step 4: Create buses
print("\n4. Creating 50 buses...")
Bus.objects.all().delete()  # Clear old buses

for i in range(1, 51):
    plate = f"LAT{random.randint(10000, 99999)}"
    line = random.choice(lines)  # All buses get a line
    
    Bus.objects.create(
        license_plate=plate,
        bus_line=line
    )
    
    if i % 10 == 0:
        print(f"  Created {i} buses...")

print(f"Total buses: {Bus.objects.count()}")

# Step 5: Final check
print("\n" + "=" * 50)
print("FINAL STATUS:")
print("=" * 50)

active_buses = Bus.objects.filter(bus_line__isnull=False).count()
total_buses = Bus.objects.count()

print(f"Bus Lines: {BusLine.objects.count()}")
print(f"Bus Stops: {BusStop.objects.count()}")
print(f"Total Buses: {total_buses}")
print(f"Active Buses: {active_buses}")
print("=" * 50)

if active_buses > 0:
    print("\nSUCCESS! Test now:")
    print("http://localhost:8000/api/buses/?bus_line__isnull=False")
    print("http://localhost:8000/api/bus-lines/")
else:
    print("\nERROR: No active buses!")

print("=" * 50)
