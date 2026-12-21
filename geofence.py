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
                    f"Nokta {i}: evden {distance:.0f} m uzakta (sınır {self.radius_m:.0f} m)"
                )
            if altitude > self.max_altitude_m:
                problems.append(
                    f"Nokta {i}: irtifa {altitude:.0f} m (sınır {self.max_altitude_m:.0f} m)"
                )
            if altitude < 0:
                problems.append(f"Nokta {i}: irtifa yerin altında ({altitude:.0f} m)")
        return problems
