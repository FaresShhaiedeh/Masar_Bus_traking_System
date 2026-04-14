import random
from bus_tracking.models import Bus, BusLine

lines = list(BusLine.objects.all())

if not lines:
    print("No bus lines found!")
else:
    buses = Bus.objects.all()
    print(f"Total buses: {buses.count()}")
    
    updated = 0
    for bus in buses:
        if not bus.bus_line:
            bus.bus_line = random.choice(lines)
            bus.save()
            updated += 1
    
    print(f"Updated: {updated} buses")
    
    active = Bus.objects.filter(bus_line__isnull=False).count()
    total = Bus.objects.count()
    
    print(f"Active buses: {active}/{total}")
    print("Done!")
