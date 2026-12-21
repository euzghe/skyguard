"""Akıllı batarya failsafe: "eve dönmeye yetecek kadar şarj kaldı mı?"

Sabit eşik (örneğin %20'de dön) ya çok erken ya çok geç kalır: evin yanındaki drone için %20
fazlasıyla yeterli, 2 km uzaktaki drone için ise yetmeyebilir. Burada dönüş eşiği her an,
drone'un uzaklığına ve batarya tüketim hızına göre yeniden hesaplanır.
"""
from dataclasses import dataclass

Sample = tuple[float, float]  # (zaman_s, şarj_%)


def drain_rate(samples: list[Sample]) -> float | None:
    """Son ölçümlerden saniye başına şarj tüketimi (%/s). En küçük kareler eğimi kullanılır.

    Tek bir okuma gürültülü olabilir; birkaç saniyelik pencere üzerinden eğim, anlık
    dalgalanmalara karşı daha kararlı bir tahmin verir. Yeterli veri yoksa None döner.
    """
    if len(samples) < 2:
        return None
    n = len(samples)
    mean_t = sum(t for t, _ in samples) / n
    mean_p = sum(p for _, p in samples) / n
    var_t = sum((t - mean_t) ** 2 for t, _ in samples)
    if var_t == 0:
        return None
    slope = sum((t - mean_t) * (p - mean_p) for t, p in samples) / var_t
    return max(-slope, 0.0)  # şarj azalıyorsa eğim negatiftir; tüketimi pozitif döndür


@dataclass(frozen=True)
class ReturnModel:
    cruise_speed_m_s: float = 5.0  # eve dönüş hızı
    descent_speed_m_s: float = 1.0  # iniş hızı
    overhead_s: float = 15.0  # fren, RTL tırmanışı, dönüş manevrası için pay
    reserve_pct: float = 10.0  # inişte en az bu kadar şarj kalsın

    def time_to_home_s(self, distance_m: float, altitude_m: float) -> float:
        return distance_m / self.cruise_speed_m_s + altitude_m / self.descent_speed_m_s + self.overhead_s

    def return_cost_pct(self, distance_m: float, altitude_m: float, rate_pct_s: float) -> float:
        """Eve dönüp inmek için gereken şarj (%)."""
        return self.time_to_home_s(distance_m, altitude_m) * rate_pct_s

    def must_return(self, battery_pct: float, distance_m: float, altitude_m: float, rate_pct_s: float) -> bool:
        """Şimdi dönmezsek, inişte yedek şarjın altına düşer miyiz?"""
        return battery_pct - self.return_cost_pct(distance_m, altitude_m, rate_pct_s) <= self.reserve_pct
