"""Uçuş sırasında batarya izleme: dönüş maliyeti her an yeniden hesaplanır."""
import asyncio
import math
from collections import deque

from mavsdk_grpc import System

from battery import ReturnModel, drain_rate
from geo import to_local

# Şarj %1'lik adımlarla raporlanıyor (niceleme gürültüsü). Uzun pencere bu basamakların etkisini azaltır.
WINDOW_S = 20.0
# Güvenlik kararında iyimser olmamak için son tahminlerin en yükseği kullanılır
RATE_HISTORY = 5
REPORT_EVERY_S = 3.0


class BatteryMonitor:
    def __init__(self, drone: System, home_lat: float, home_lon: float, model: ReturnModel = ReturnModel()):
        self.drone = drone
        self.home = (home_lat, home_lon)
        self.model = model

        self.distance_m = 0.0
        self.altitude_m = 0.0
        self.last_pct: float | None = None  # en son okunan şarj (iniş anını ölçmek için)
        self.triggered_at_pct: float | None = None
        self.triggered_at_s: float | None = None
        self.predicted_return_s: float | None = None

    async def _track_position(self) -> None:
        async for p in self.drone.telemetry.position():
            north, east = to_local(*self.home, p.latitude_deg, p.longitude_deg)
            self.distance_m = math.hypot(north, east)
            self.altitude_m = p.relative_altitude_m

    async def run(self) -> None:
        """Görev bitene kadar çalışır; dönüş kararından sonra da şarjı kaydetmeye devam eder."""
        position_task = asyncio.create_task(self._track_position())
        try:
            await self._watch()
        finally:
            position_task.cancel()

    async def _watch(self) -> None:
        loop = asyncio.get_running_loop()
        samples: deque[tuple[float, float]] = deque()
        recent_rates: deque[float] = deque(maxlen=RATE_HISTORY)
        last_report = 0.0

        async for battery in self.drone.telemetry.battery():
            now = loop.time()
            pct = battery.remaining_percent
            self.last_pct = pct
            if self.triggered_at_s is not None:
                continue  # karar verildi; sadece şarjı kaydediyoruz

            samples.append((now, pct))
            while samples and now - samples[0][0] > WINDOW_S:
                samples.popleft()

            rate = drain_rate(list(samples))
            if rate is None or now - samples[0][0] < 5.0:  # tahmin için en az 5 sn veri
                continue
            recent_rates.append(rate)
            safe_rate = max(recent_rates)  # muhafazakâr tahmin

            cost = self.model.return_cost_pct(self.distance_m, self.altitude_m, safe_rate)
            spare = pct - cost - self.model.reserve_pct

            if now - last_report >= REPORT_EVERY_S:
                print(f"🔋 %{pct:4.1f} | tüketim %{safe_rate:.2f}/s | evden {self.distance_m:3.0f} m "
                      f"| dönüş maliyeti %{cost:4.1f} | yedek sonrası pay %{spare:4.1f}")
                last_report = now

            if self.model.must_return(pct, self.distance_m, self.altitude_m, safe_rate):
                self.predicted_return_s = self.model.time_to_home_s(self.distance_m, self.altitude_m)
                print(f"🪫 Batarya kararı: %{pct:.1f} kaldı, dönüş %{cost:.1f} tutuyor "
                      f"(tahmini {self.predicted_return_s:.0f} sn), yedek %{self.model.reserve_pct:.0f} → eve dönülüyor (RTL)")
                self.triggered_at_pct = pct
                self.triggered_at_s = now
                await self.drone.action.return_to_launch()
