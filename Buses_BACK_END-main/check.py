from bus_tracking.models import Bus, BusLine, BusStop

print("Checking database...")
print("-" * 40)

lines_count = BusLine.objects.count()
buses_count = Bus.objects.count()
stops_count = BusStop.objects.count()
active_buses = Bus.objects.filter(bus_line__isnull=False).count()

print(f"Bus Lines: {lines_count}")
print(f"Bus Stops: {stops_count}")
print(f"Total Buses: {buses_count}")
print(f"Active Buses: {active_buses}")
print("-" * 40)

if buses_count > 0:
    print("\nFirst 5 buses:")
    for bus in Bus.objects.all()[:5]:
        line_name = bus.bus_line.route_name if bus.bus_line else "NO LINE"
        print(f"  - {bus.license_plate} -> {line_name}")
else:
    print("No buses found!")

if lines_count == 0:
    print("\nWARNING: No bus lines! Need to create lines first!")
