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


def to_local(home_lat: float, home_lon: float, lat: float, lon: float) -> tuple[float, float]:
    """offset() fonksiyonunun tersi: bir koordinatın evden (kuzey m, doğu m) uzaklığı."""
    north = math.radians(lat - home_lat) * EARTH_RADIUS_M
    east = math.radians(lon - home_lon) * EARTH_RADIUS_M * math.cos(math.radians(home_lat))
    return north, east
