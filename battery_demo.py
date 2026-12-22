"""Akıllı batarya failsafe senaryosu.

Drone evden 80 m uzağa gidip orada bekler ("keşif"). Simüle batarya hızla boşalır.
İzleyici, eve dönüş için gereken şarjı her an hesaplar ve tam zamanında drone'u geri çağırır.
İnişte kalan şarj, belirlenen yedeğe (%10) yakın olmalı: ne çok erken ne çok geç.
"""
import argparse
import asyncio

import results
import sim_battery
from battery_monitor import BatteryMonitor
from geo import offset
from vehicle import connect

ALTITUDE_M = 20.0
SURVEY_NORTH_M = 80.0
# PX4 SITL batarya simülatörü: tamamen boşalma süresi (s) ve inebileceği en düşük şarj (%)
SIM_BAT_DRAIN_S = 150.0
SIM_BAT_MIN_PCT = 1.0


async def main(result_json: str | None = None) -> None:
    drone = await connect()

    await sim_battery.set_drain(drone, SIM_BAT_DRAIN_S, SIM_BAT_MIN_PCT)
    print(f"Simüle batarya: {SIM_BAT_DRAIN_S:.0f} sn'de boşalacak şekilde ayarlandı")

    home = await anext(drone.telemetry.home())
    battery = await anext(drone.telemetry.battery())
    print(f"Başlangıç şarjı: %{battery.remaining_percent:.1f}")

    await drone.action.set_takeoff_altitude(ALTITUDE_M)
    await drone.action.arm()
    await drone.action.takeoff()
    async for position in drone.telemetry.position():
        if position.relative_altitude_m > ALTITUDE_M - 1:
            break

    monitor = BatteryMonitor(drone, home.latitude_deg, home.longitude_deg)
    monitor_task = asyncio.create_task(monitor.run())

    lat, lon = offset(home.latitude_deg, home.longitude_deg, SURVEY_NORTH_M, 0)
    print(f"🔭 Keşif noktasına gidiliyor: {SURVEY_NORTH_M:.0f} m kuzey, orada beklenecek")
    await drone.action.goto_location(lat, lon, home.absolute_altitude_m + ALTITUDE_M, 0)

    async for in_air in drone.telemetry.in_air():
        if not in_air:
            break
    # Simüle batarya motorlar durunca kendini doldurur; bu yüzden iniş anındaki son okumayı kullanıyoruz
    landed_pct = monitor.last_pct
    landed_at = asyncio.get_running_loop().time()
    monitor_task.cancel()

    print("\n📊 Sonuç")
    if monitor.triggered_at_pct is not None:
        actual_return_s = landed_at - monitor.triggered_at_s
        print(f"   dönüş kararı anındaki şarj: %{monitor.triggered_at_pct:.1f}")
        print(f"   dönüş süresi:               tahmin {monitor.predicted_return_s:.0f} sn, gerçek {actual_return_s:.0f} sn")
    print(f"   inişteki şarj:              %{landed_pct:.1f} (hedef yedek: %10)")

    # Sonraki deneyler hızlı boşalan bataryayla başlamasın
    await sim_battery.reset(drone)

    results.write(result_json, {
        "reserve_pct": monitor.model.reserve_pct,
        "triggered_at_pct": monitor.triggered_at_pct,
        "landed_pct": landed_pct,
        "predicted_return_s": monitor.predicted_return_s,
        "actual_return_s": (landed_at - monitor.triggered_at_s) if monitor.triggered_at_s else None,
    })


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--result-json", help="sonucu bu dosyaya yaz (otomatik testler için)")
    args = parser.parse_args()
    asyncio.run(main(args.result_json))
