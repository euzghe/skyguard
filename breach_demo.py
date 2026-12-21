"""Geofence ihlali senaryosu.

Uçuş öncesi kontrolü atlayan "hatalı" bir komut simüle edilir: drone 150 m kuzeye gönderilir,
sınır ise 100 m. İzleyicinin drone'u sınırda yakalayıp eve döndürmesi beklenir.
"""
import asyncio

from geo import offset
from geofence import CylinderGeofence
from monitor import watch_geofence
from vehicle import connect

FENCE = CylinderGeofence(radius_m=100, max_altitude_m=60)
ROGUE_TARGET_NORTH_M = 150
ALTITUDE_M = 20.0


async def main() -> None:
    drone = await connect()
    home = await anext(drone.telemetry.home())

    await drone.action.set_takeoff_altitude(ALTITUDE_M)
    await drone.action.arm()
    await drone.action.takeoff()
    print("Kalkış yapıldı, irtifa bekleniyor...")
    async for position in drone.telemetry.position():
        if position.relative_altitude_m > ALTITUDE_M - 1:
            break

    # İzleyici arka planda çalışmaya başlar
    monitor = asyncio.create_task(watch_geofence(drone, FENCE, home.latitude_deg, home.longitude_deg))

    lat, lon = offset(home.latitude_deg, home.longitude_deg, ROGUE_TARGET_NORTH_M, 0)
    print(f"😈 Hatalı komut: {ROGUE_TARGET_NORTH_M} m kuzeye git (sınır {FENCE.radius_m:.0f} m)")
    await drone.action.goto_location(lat, lon, home.absolute_altitude_m + ALTITUDE_M, 0)

    await monitor  # izleyici ihlali yakalayıp RTL verene kadar bekle

    async for in_air in drone.telemetry.in_air():
        if not in_air:
            break
    print("Drone eve döndü ve indi ✅")


if __name__ == "__main__":
    asyncio.run(main())
