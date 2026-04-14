import random
from bus_tracking.models import Bus, BusLine

print("=" * 60)
print("Updating buses to make them active...")
print("=" * 60)

lines = list(BusLine.objects.all())

if not lines:
    print("No bus lines found!")
else:
    buses = Bus.objects.all()
    print(f"Total buses found: {buses.count()}")
    
    updated_count = 0
    for bus in buses:
        if not bus.bus_line:
            bus.bus_line = random.choice(lines)
            bus.save()
            updated_count += 1
    
    print(f"Updated {updated_count} buses")
    
    active_buses = Bus.objects.filter(bus_line__isnull=False).count()
    total_buses = Bus.objects.count()
    
    print("=" * 60)
    print("Result:")
    print("=" * 60)
    print(f"Total buses: {total_buses}")
    print(f"Active buses: {active_buses}")
    print(f"Inactive buses: {total_buses - active_buses}")
    print("=" * 60)
    
    if active_buses > 0:
        print("Done! Test now:")
        print("http://localhost:8000/api/buses/?bus_line__isnull=False")
    
print("=" * 60)
