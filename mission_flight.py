"""Kare rota görevi: kalkış noktasının etrafında 40 metrelik bir kare uç, sonra eve dön."""
import asyncio

from mavsdk.mission import MissionItem, MissionPlan

from geo import offset
from vehicle import connect

ALTITUDE_M = 15.0
SPEED_M_S = 5.0
# Kalkış noktasına göre (kuzey, doğu) metre
SQUARE = [(40, 0), (40, 40), (0, 40), (0, 0)]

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


async def main() -> None:
    drone = await connect()

    home = await anext(drone.telemetry.home())
    print(f"Ev konumu: {home.latitude_deg:.6f}, {home.longitude_deg:.6f}")

    items = [waypoint(*offset(home.latitude_deg, home.longitude_deg, n, e)) for n, e in SQUARE]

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


if __name__ == "__main__":
    asyncio.run(main())
