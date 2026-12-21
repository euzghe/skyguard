"""Geofence: drone'un çıkmasına izin verilmeyen görünmez sınır.

Sınır, kalkış noktasını merkez alan bir silindir: yatayda yarıçap, dikeyde azami irtifa.
Noktalar yerel koordinatlarda verilir: kalkış noktasına göre (kuzey m, doğu m, irtifa m).
"""
import math
from dataclasses import dataclass

LocalPoint = tuple[float, float, float]  # (kuzey_m, dogu_m, irtifa_m)


@dataclass(frozen=True)
class CylinderGeofence:
    radius_m: float
    max_altitude_m: float

    def violations(self, points: list[LocalPoint]) -> list[str]:
        """Sınır dışındaki her nokta için okunur bir hata mesajı döndürür. Boş liste = rota güvenli.

        Sadece noktaları kontrol etmek yeterli: silindir dışbükey (konveks) bir şekil, yani
        içindeki iki noktayı birleştiren düz çizgi de tamamen içinde kalır. Rota noktalar arasında
        düz çizgilerle uçulduğu ve ev (merkez) de içeride olduğu için eve dönüş yolu da güvenli.
        """
        problems = []
        for i, (north, east, altitude) in enumerate(points, start=1):
            distance = math.hypot(north, east)
            if distance > self.radius_m:
                problems.append(
                    f"Nokta {i}: evden {distance:.1f} m uzakta (sınır {self.radius_m:.0f} m)"
                )
            if altitude > self.max_altitude_m:
                problems.append(
                    f"Nokta {i}: irtifa {altitude:.0f} m (sınır {self.max_altitude_m:.0f} m)"
                )
            if altitude < 0:
                problems.append(f"Nokta {i}: irtifa yerin altında ({altitude:.0f} m)")
        return problems


def stopping_distance(speed_m_s: float, reaction_s: float = 0.5, decel_m_s2: float = 2.5) -> float:
    """Drone'un şu anki hızından tamamen durana kadar alacağı yol.

    İki parça: tepki süresinde (telemetri gecikmesi + komutun ulaşması) aynı hızla gidilen yol,
    ve frenleme yolu v² / (2a). Hız iki katına çıkınca frenleme yolu dört katına çıkar.
    """
    if speed_m_s <= 0:
        return 0.0
    return speed_m_s * reaction_s + speed_m_s**2 / (2 * decel_m_s2)


def outward_speed(north_m: float, east_m: float, v_north: float, v_east: float) -> float:
    """Hızın evden uzaklaşma yönündeki bileşeni (m/s). Eve doğru ya da teğet gidiyorsa ≤ 0.

    Sınıra paralel uçan hızlı bir drone tehlikede değildir; önemli olan dışarı doğru hız.
    """
    distance = math.hypot(north_m, east_m)
    if distance < 1e-6:  # tam evin üstünde: her yön "dışarı"
        return math.hypot(v_north, v_east)
    return (north_m * v_north + east_m * v_east) / distance
