import os
import django
import sys
import datetime
from django.utils import timezone
import random

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'BusTrackingSystem.settings')
django.setup()

from bus_tracking.models import Bus, BusLine, BusLineStop, BusLocationLog, Location

def main():
    buses = list(Bus.objects.all())
    lines = list(BusLine.objects.all())
    
    if not buses or not lines:
        print("يرجى التأكد من وجود باصات وخطوط في قاعدة البيانات.")
        return
        
    # نربط أول باصين بخطوط لضمان وجود مسار
    bus1 = buses[0]
    bus2 = buses[1] if len(buses) > 1 else buses[0]
    
    bus1.bus_line = lines[0]
    bus1.save()
    
    bus2.bus_line = lines[1] if len(lines) > 1 else lines[0]
    bus2.save()
    
    print(f"تم تسجيل الباص {bus1.license_plate} على المسار {bus1.bus_line.route_name}")
    print(f"تم تسجيل الباص {bus2.license_plate} على المسار {bus2.bus_line.route_name}")

    # تفريغ السجلات السابقة حتى لا تتراكم
    BusLocationLog.objects.all().delete()
    
    # دالة لبناء سجلات رحلة لباص معين
    def create_logs_for_bus(bus, compliance_type="high"):
        stops = list(BusLineStop.objects.filter(bus_line=bus.bus_line).order_by('order').select_related('bus_stop__location'))
        if not stops:
            print(f"لا توجد محطات في خط الباص {bus.license_plate}")
            return
            
        # نبدأ قبل ساعتين من الآن
        start_time = timezone.now() - datetime.timedelta(hours=2)
        
        logs_to_create = []
        num_logs = 20
        time_increment = datetime.timedelta(minutes=6)
        
        for i in range(num_logs):
            stop_idx = i % len(stops)
            stop = stops[stop_idx]
            
            lat = stop.bus_stop.location.latitude
            lon = stop.bus_stop.location.longitude
            
            # إذا كان الباص ملتزماً، الإحداثيات تكون قريبة جداً 
            # إذا كان غير ملتزم، نضيف انحرافات كبيرة ببعض النقاط
            if compliance_type == "high":
                # مسافة قريبة جداً للإحداثيات
                lat += random.uniform(-0.0001, 0.0001)
                lon += random.uniform(-0.0001, 0.0001)
            else:
                if i % 3 == 0:
                    # يبعد عن المسار بشكل كبير جداً لتسجيل نسبة التزام منخفضة
                    lat += 0.03  
                    lon += 0.03
                else:
                    lat += random.uniform(-0.0001, 0.0001)
                    lon += random.uniform(-0.0001, 0.0001)
                    
            loc = Location.objects.create(latitude=lat, longitude=lon)
            
            log = BusLocationLog(
                bus=bus,
                location=loc,
                speed=float(random.randint(20, 60)),
                timestamp=start_time + (time_increment * i)
            )
            logs_to_create.append(log)
            
        BusLocationLog.objects.bulk_create(logs_to_create)
        print(f"تم إضافة {num_logs} نقاط GPS وهمية للباص {bus.license_plate} - مستوى الالتزام: {compliance_type}")

    # باص رقم 1 ملتزم بالمسار
    create_logs_for_bus(bus1, "high")
    
    # باص رقم 2 غير ملتزم بالمسار
    create_logs_for_bus(bus2, "low")
    
    print("\n✅ تمت محاكاة الرحلات بنجاح! السجلات جاهزة للسحب من n8n.")

if __name__ == "__main__":
    main()
