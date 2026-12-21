"""Uçuş sırasında geofence izleme.

Uçuş öncesi kontrol rotayı doğrular, ama drone yine de sınıra gidebilir: rüzgâr, sensör hatası
ya da operatörün elle verdiği yanlış bir komut. Bu modül konum akışını sürekli izler ve
sınır aşılırsa drone'u eve döndürür (RTL).
"""
from mavsdk import System

from geo import to_local
from geofence import CylinderGeofence

WARNING_RATIO = 0.8  # sınırın %80'ine gelince uyar


async def watch_geofence(drone: System, fence: CylinderGeofence, home_lat: float, home_lon: float) -> None:
    """Sınır aşılana kadar konumu izler; aşılınca RTL komutu verip döner."""
    warned = False
    async for position in drone.telemetry.position():
        north, east = to_local(home_lat, home_lon, position.latitude_deg, position.longitude_deg)
        altitude = position.relative_altitude_m

        problems = fence.violations([(north, east, altitude)])
        if problems:
            print(f"🚨 GEOFENCE İHLALİ: {problems[0].removeprefix('Nokta 1: ')}")
            print("🚨 Eve dönülüyor (RTL)")
            await drone.action.return_to_launch()
            return

        distance = (north**2 + east**2) ** 0.5
        if not warned and distance > fence.radius_m * WARNING_RATIO:
            print(f"⚠️  Sınıra yaklaşılıyor: evden {distance:.0f} m (sınır {fence.radius_m:.0f} m)")
            warned = True
