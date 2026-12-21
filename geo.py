"""Coğrafi yardımcılar: metre cinsinden kaydırma <-> enlem/boylam."""
import math

EARTH_RADIUS_M = 6_371_000.0


def offset(lat_deg: float, lon_deg: float, north_m: float, east_m: float) -> tuple[float, float]:
    """Bir noktayı kuzeye ve doğuya verilen metre kadar kaydırır.

    Birkaç kilometreye kadar mesafelerde dünyayı düz kabul etmek yeterince doğrudur.
    Boylam derecesinin metre karşılığı ekvatordan kutba doğru küçüldüğü için cos(enlem) ile düzeltilir.
    """
    dlat = north_m / EARTH_RADIUS_M
    dlon = east_m / (EARTH_RADIUS_M * math.cos(math.radians(lat_deg)))
    return lat_deg + math.degrees(dlat), lon_deg + math.degrees(dlon)
