"""Bağlantı kopması senaryoları: yer yazılımı yokken drone'u kim korur?

Drone kalkar ve "hatalı" bir komutla 150 m kuzeye gönderilir (sınır 100 m). Ardından program
kapanır: yerdeki izleyici artık yok. Drone'u sadece PX4'e yüklenmiş geofence koruyabilir.

Sonucu canlı panelden izle: python -m dashboard.server  →  http://localhost:8080
(Panel GCS kanalından bağlı; bu program kapansa da görmeye devam eder.)

Modlar:
  --mode none      PX4'te geofence yok: drone 150 m'ye gider ve orada kalır
  --mode reject    geofence komuttan ÖNCE yüklü: PX4 sınır dışı hedefi hiç kabul etmez
  --mode inflight  geofence drone YOLDAYKEN yüklenir (geçici uçuş yasağı ilan edildi):
                   PX4 sınırı kendi başına uygulamalı (varsayılan)
"""
import argparse
import asyncio
import math

import onboard_fence
import sim_battery
from geo import offset, to_local
from geofence import CylinderGeofence
from vehicle import connect

FENCE = CylinderGeofence(radius_m=100, max_altitude_m=60)
ROGUE_TARGET_NORTH_M = 150
ALTITUDE_M = 20.0
TFR_ANNOUNCED_AT_M = 40  # inflight modunda yasak bu mesafede ilan edilir


async def main(mode: str) -> None:
    drone = await connect()
    home = await anext(drone.telemetry.home())
    await sim_battery.reset(drone)  # battery_demo'dan kalan hızlı boşalma ayarını geri al

    await onboard_fence.remove(drone)
    if mode == "reject":
        await onboard_fence.install(drone, FENCE, home.latitude_deg, home.longitude_deg)

    await drone.action.set_takeoff_altitude(ALTITUDE_M)
    await drone.action.arm()
    await drone.action.takeoff()
    async for position in drone.telemetry.position():
        if position.relative_altitude_m > ALTITUDE_M - 1:
            break

    lat, lon = offset(home.latitude_deg, home.longitude_deg, ROGUE_TARGET_NORTH_M, 0)
    print(f"😈 Komut: {ROGUE_TARGET_NORTH_M} m kuzeye git (sınır {FENCE.radius_m:.0f} m)")
    await drone.action.goto_location(lat, lon, home.absolute_altitude_m + ALTITUDE_M, 0)

    if mode == "inflight":
        async for p in drone.telemetry.position():
            north, east = to_local(home.latitude_deg, home.longitude_deg, p.latitude_deg, p.longitude_deg)
            if math.hypot(north, east) >= TFR_ANNOUNCED_AT_M:
                break
        print(f"📢 Drone {TFR_ANNOUNCED_AT_M} m'deyken geçici uçuş yasağı ilan edildi, sınır PX4'e gönderiliyor")
        await onboard_fence.install(drone, FENCE, home.latitude_deg, home.longitude_deg)

    print("📡✂️  Bağlantı koptu: yer yazılımı kapanıyor. Gerisini panelden izle.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--mode", choices=["none", "reject", "inflight"], default="inflight")
    args = parser.parse_args()
    asyncio.run(main(args.mode))
