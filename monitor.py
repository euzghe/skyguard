"""Uçuş sırasında geofence izleme.

Uçuş öncesi kontrol rotayı doğrular, ama drone yine de sınıra gidebilir: rüzgâr, sensör hatası
ya da operatörün elle verdiği yanlış bir komut. Bu modül konum ve hız akışlarını sürekli izler.

İki mod:
- reaktif:    sınır aşılınca müdahale eder (drone fren mesafesi kadar dışarı taşar)
- tahminsel:  "şimdi frene bassam sınırı aşar mıyım?" diye sorar ve gerekiyorsa önceden müdahale eder

Müdahale iki adımlı: önce fren (drone'a "tam şu an bulunduğun noktaya git" denir), drone durunca RTL (eve dön).

Neden HOLD komutu değil? goto_location PX4'te "reposition" komutudur ve drone'u zaten HOLD moduna
alır, hedefi de bu modun içinde saklar. Drone HOLD'dayken tekrar HOLD istemek hiçbir şeyi değiştirmez,
drone eski hedefe gitmeye devam eder. Ölçümle bulduk: HOLD sonrası drone 148.6 m'ye kadar gitti.
"""
import asyncio
import math

from mavsdk_grpc import System

from geo import to_local
from geofence import CylinderGeofence, outward_speed, stopping_distance

WARNING_RATIO = 0.8  # sınırın %80'ine gelince uyar
REPORT_STEPS = 10  # sınırı 10 dilime böl, her dilimde mesafeyi bildir (100 m sınır → her 10 m)
STOPPED_SPEED_M_S = 1.0  # bu hızın altına inince fren tamam sayılır


class GeofenceMonitor:
    def __init__(self, drone: System, fence: CylinderGeofence, home_lat: float, home_lon: float,
                 predictive: bool = True):
        self.drone = drone
        self.fence = fence
        self.home = (home_lat, home_lon)
        self.predictive = predictive

        self.velocity = (0.0, 0.0)  # (kuzey, doğu) m/s, ayrı bir akıştan güncellenir
        self.max_distance_m = 0.0
        self.triggered_at_m: float | None = None

    async def _track_velocity(self) -> None:
        async for v in self.drone.telemetry.velocity_ned():
            self.velocity = (v.north_m_s, v.east_m_s)

    async def run(self) -> None:
        """Görev bitene kadar çalışır; çağıran taraf işi bitince görevi iptal eder."""
        velocity_task = asyncio.create_task(self._track_velocity())
        try:
            await self._watch()
        finally:
            velocity_task.cancel()

    async def _watch(self) -> None:
        step_m = self.fence.radius_m / REPORT_STEPS
        last_band = 0
        warned = False
        state = "flying"  # flying → braking → returning

        async for position in self.drone.telemetry.position():
            north, east = to_local(*self.home, position.latitude_deg, position.longitude_deg)
            altitude = position.relative_altitude_m
            distance = math.hypot(north, east)
            self.max_distance_m = max(self.max_distance_m, distance)

            band = int(distance // step_m)
            if band != last_band:
                arrow = "↗ uzaklaşıyor" if band > last_band else "↙ yaklaşıyor"
                print(f"📍 evden {band * step_m:.0f} m  ({arrow}, irtifa {altitude:.0f} m)")
                last_band = band

            if state == "braking":
                if math.hypot(*self.velocity) < STOPPED_SPEED_M_S:
                    print(f"🛑 Durdu: evden {distance:.1f} m. Eve dönülüyor (RTL)")
                    await self.drone.action.return_to_launch()
                    state = "returning"
                continue
            if state == "returning":
                continue

            v_out = outward_speed(north, east, *self.velocity)
            margin = stopping_distance(v_out) if self.predictive else 0.0
            breached = bool(self.fence.violations([(north, east, altitude)]))
            will_breach = distance + margin >= self.fence.radius_m

            if breached or will_breach:
                label = "GEOFENCE İHLALİ" if breached else "TAHMİNİ İHLAL"
                print(f"🚨 {label}: evden {distance:.1f} m, dışa hız {v_out:.1f} m/s, "
                      f"fren mesafesi {margin:.1f} m → fren")
                # Yeni hedef = şu anki konum: drone eski hedefi bırakıp frenler
                await self.drone.action.goto_location(
                    position.latitude_deg, position.longitude_deg, position.absolute_altitude_m, float("nan")
                )
                self.triggered_at_m = distance
                state = "braking"
                continue

            if not warned and distance > self.fence.radius_m * WARNING_RATIO:
                print(f"⚠️  Sınıra yaklaşılıyor: evden {distance:.0f} m (sınır {self.fence.radius_m:.0f} m)")
                warned = True
