"""Geofence ihlali senaryosu.

Uçuş öncesi kontrolü atlayan "hatalı" bir komut simüle edilir: drone 150 m kuzeye gönderilir,
sınır ise 100 m. İzleyicinin drone'u yakalayıp eve döndürmesi beklenir.

    python breach_demo.py              # tahminsel (varsayılan)
    python breach_demo.py --reactive   # karşılaştırma için: sınır aşılınca müdahale
"""
import argparse
import asyncio

import onboard_fence
import results
import sim_battery
from geo import offset
from geofence import CylinderGeofence
from monitor import GeofenceMonitor
from vehicle import connect

FENCE = CylinderGeofence(radius_m=100, max_altitude_m=60)
ROGUE_TARGET_NORTH_M = 150
ALTITUDE_M = 20.0


async def main(predictive: bool, result_json: str | None = None) -> None:
    drone = await connect()
    home = await anext(drone.telemetry.home())
    await sim_battery.reset(drone)  # battery_demo'dan kalan hızlı boşalma ayarını geri al
    # Sadece kendi izleyicimizi ölçmek için PX4'teki geofence kapatılır (link_loss_demo açmış olabilir)
    await onboard_fence.remove(drone)

    await drone.action.set_takeoff_altitude(ALTITUDE_M)
    await drone.action.arm()
    await drone.action.takeoff()
    print("Kalkış yapıldı, irtifa bekleniyor...")
    async for position in drone.telemetry.position():
        if position.relative_altitude_m > ALTITUDE_M - 1:
            break

    monitor = GeofenceMonitor(drone, FENCE, home.latitude_deg, home.longitude_deg, predictive=predictive)
    monitor_task = asyncio.create_task(monitor.run())
    print(f"İzleyici modu: {'tahminsel' if predictive else 'reaktif'}")

    lat, lon = offset(home.latitude_deg, home.longitude_deg, ROGUE_TARGET_NORTH_M, 0)
    print(f"😈 Hatalı komut: {ROGUE_TARGET_NORTH_M} m kuzeye git (sınır {FENCE.radius_m:.0f} m)")
    await drone.action.goto_location(lat, lon, home.absolute_altitude_m + ALTITUDE_M, 0)

    # İzleyici müdahale edecek; drone eve dönüp inene kadar bekle
    async for in_air in drone.telemetry.in_air():
        if not in_air:
            break
    monitor_task.cancel()

    overshoot = monitor.max_distance_m - FENCE.radius_m
    print("\n📊 Sonuç")
    print(f"   müdahale anındaki mesafe: {monitor.triggered_at_m:.1f} m")
    print(f"   ulaşılan en uzak nokta:   {monitor.max_distance_m:.1f} m (sınır {FENCE.radius_m:.0f} m)")
    print(f"   sınır aşımı:              {max(overshoot, 0):.1f} m")
    results.write(result_json, {
        "predictive": predictive,
        "fence_radius_m": FENCE.radius_m,
        "triggered_at_m": monitor.triggered_at_m,
        "max_distance_m": monitor.max_distance_m,
        "overshoot_m": max(overshoot, 0.0),
    })


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--reactive", action="store_true", help="tahmin yapmadan, sınır aşılınca müdahale et")
    parser.add_argument("--result-json", help="sonucu bu dosyaya yaz (otomatik testler için)")
    args = parser.parse_args()
    asyncio.run(main(predictive=not args.reactive, result_json=args.result_json))
