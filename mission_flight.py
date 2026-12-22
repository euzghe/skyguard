"""Kare rota görevi: kalkış noktasının etrafında kare uç, sonra eve dön.

Rota yüklenmeden önce geofence'e göre kontrol edilir; sınırı aşan görev hiç başlamaz.
Örnek: python mission_flight.py --side 40   (güvenli)
       python mission_flight.py --side 150  (reddedilir)
"""
import argparse
import asyncio
import sys

from mavsdk_grpc.mission import MissionItem, MissionPlan

import results
from geo import offset
from geofence import CylinderGeofence
from vehicle import connect

ALTITUDE_M = 15.0
SPEED_M_S = 5.0
FENCE = CylinderGeofence(radius_m=100, max_altitude_m=60)


def square_route(side_m: float) -> list[tuple[float, float]]:
    """Kalkış noktasından başlayan kare rota, (kuzey, doğu) metre."""
    return [(side_m, 0), (side_m, side_m), (0, side_m), (0, 0)]

NAN = float("nan")  # MAVSDK'da "varsayılanı kullan" anlamına gelir


def waypoint(lat: float, lon: float) -> MissionItem:
    return MissionItem(
        latitude_deg=lat,
        longitude_deg=lon,
        relative_altitude_m=ALTITUDE_M,
        speed_m_s=SPEED_M_S,
        is_fly_through=True,  # noktada durmadan geç
        gimbal_pitch_deg=NAN,
        gimbal_yaw_deg=NAN,
        camera_action=MissionItem.CameraAction.NONE,
        loiter_time_s=NAN,
        camera_photo_interval_s=NAN,
        acceptance_radius_m=1.0,  # noktaya 1 m yaklaşınca ulaşılmış say
        yaw_deg=NAN,
        camera_photo_distance_m=NAN,
        vehicle_action=MissionItem.VehicleAction.NONE,
    )


async def main(side_m: float, result_json: str | None = None) -> None:
    route = square_route(side_m)

    # Uçuş öncesi güvenlik kontrolü: drone'a bağlanmadan önce, yerde yapılır
    problems = FENCE.violations([(n, e, ALTITUDE_M) for n, e in route])
    if problems:
        print("⛔ Görev reddedildi, rota geofence dışına çıkıyor:")
        for problem in problems:
            print(f"  - {problem}")
        results.write(result_json, {"accepted": False, "problems": problems})
        sys.exit(1)
    print(f"Rota geofence içinde ✅ (yarıçap {FENCE.radius_m:.0f} m, azami irtifa {FENCE.max_altitude_m:.0f} m)")

    drone = await connect()

    home = await anext(drone.telemetry.home())
    print(f"Ev konumu: {home.latitude_deg:.6f}, {home.longitude_deg:.6f}")

    items = [waypoint(*offset(home.latitude_deg, home.longitude_deg, n, e)) for n, e in route]

    await drone.mission.set_return_to_launch_after_mission(True)
    await drone.mission.upload_mission(MissionPlan(items))
    print(f"{len(items)} noktalık görev yüklendi ✅")

    print("Motorlar çalıştırılıyor ve görev başlıyor 🚁")
    await drone.action.arm()
    await drone.mission.start_mission()

    async for progress in drone.mission.mission_progress():
        print(f"  nokta {progress.current}/{progress.total}")
        if progress.current == progress.total:
            break

    print("Görev tamam, eve dönülüyor (RTL)...")
    async for in_air in drone.telemetry.in_air():
        if not in_air:
            break
    print("İndi ✅")
    results.write(result_json, {"accepted": True, "completed": True, "waypoints": len(items)})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--side", type=float, default=40, help="karenin kenar uzunluğu (m)")
    parser.add_argument("--result-json", help="sonucu bu dosyaya yaz (otomatik testler için)")
    args = parser.parse_args()
    asyncio.run(main(args.side, args.result_json))
