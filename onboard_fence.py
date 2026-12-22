"""Üçüncü savunma katmanı: geofence'i drone'un kendisine (PX4) yüklemek.

Uçuş öncesi kontrol ve uçuş sırasındaki izleyici yerde çalışır. Telsiz bağlantısı koparsa ya da
yer yazılımı çökerse ikisi de drone'a ulaşamaz. Sınırı PX4'e yüklersek drone, bağlantı olmasa
bile sınırı kendisi uygular.
"""
from mavsdk_grpc import System
from mavsdk_grpc.geofence import Circle, FenceType, GeofenceData, Point

from geofence import CylinderGeofence

GF_ACTION_RTL = 3  # PX4: sınır ihlalinde eve dön


async def install(drone: System, fence: CylinderGeofence, home_lat: float, home_lon: float) -> None:
    # Yatay sınır: evi merkez alan "içeride kal" (inclusion) çemberi
    circle = Circle(Point(home_lat, home_lon), float(fence.radius_m), FenceType.INCLUSION)
    await drone.geofence.upload_geofence(GeofenceData(polygons=[], circles=[circle]))
    # Dikey sınır ve ihlal davranışı PX4 parametreleriyle ayarlanır
    await drone.param.set_param_float("GF_MAX_VER_DIST", float(fence.max_altitude_m))
    await drone.param.set_param_int("GF_ACTION", GF_ACTION_RTL)
    print(f"🛡️  Geofence PX4'e yüklendi: yarıçap {fence.radius_m:.0f} m, azami irtifa "
          f"{fence.max_altitude_m:.0f} m, ihlalde RTL")


async def remove(drone: System) -> None:
    """Diğer demoların kendi izleyicilerini ölçebilmesi için PX4'teki sınırı kaldırır."""
    await drone.geofence.clear_geofence()
    await drone.param.set_param_int("GF_ACTION", 0)
