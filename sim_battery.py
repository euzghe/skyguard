"""PX4 SITL simüle batarya ayarları.

Bu parametreler PX4'ün parametre dosyasına kaydedilir ve simülasyon yeniden başlasa bile kalır.
battery_demo bataryayı hızlı boşaltır; diğer demolar başlamadan önce varsayılana döndürür,
yoksa batarya başka bir deneyin ortasında biter (ve PX4'ün kendi batarya failsafe'i devreye girer).
"""
from mavsdk_grpc import System

# PX4 varsayılanları: 60 sn'de boşalır ama %50'nin altına inmez (yani pratikte hiç bitmez)
DEFAULT_DRAIN_S = 60.0
DEFAULT_MIN_PCT = 50.0


async def set_drain(drone: System, drain_s: float, min_pct: float) -> None:
    await drone.param.set_param_float("SIM_BAT_DRAIN", drain_s)
    await drone.param.set_param_float("SIM_BAT_MIN_PCT", min_pct)


async def reset(drone: System) -> None:
    await set_drain(drone, DEFAULT_DRAIN_S, DEFAULT_MIN_PCT)
