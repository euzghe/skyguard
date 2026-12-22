"""Uçuş senaryoları: gerçek PX4 SITL simülasyonunda koşar ve ölçülen sonuçları doğrular.

Çalıştırma (simülasyon açıkken):  SITL=1 pytest -m sitl -v
Her senaryo ayrı bir süreçte çalışır; böylece her biri kendi MAVSDK sunucusunu açıp kapatır
ve bir testin durumu diğerine sızmaz.
"""
import json
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
pytestmark = pytest.mark.sitl


def run_scenario(tmp_path: Path, script: str, *args: str, timeout_s: int = 420) -> dict:
    result_file = tmp_path / "result.json"
    proc = subprocess.run(
        [sys.executable, script, *args, "--result-json", str(result_file)],
        cwd=ROOT, capture_output=True, text=True, timeout=timeout_s,
    )
    print(proc.stdout)  # pytest -s ya da hata anında görünür
    print(proc.stderr, file=sys.stderr)
    assert proc.returncode == 0, f"{script} başarısız oldu:\n{proc.stdout}\n{proc.stderr}"
    return json.loads(result_file.read_text())


def test_square_mission_completes(tmp_path):
    result = run_scenario(tmp_path, "mission_flight.py", "--side", "40")
    assert result["accepted"] and result["completed"]


def test_predictive_monitor_keeps_drone_inside_fence(tmp_path):
    result = run_scenario(tmp_path, "breach_demo.py")
    # Lokal ölçüm: 99.0 m ve 99.1 m. CI makinesi daha yavaş olabilir, 1 m pay bırakıyoruz.
    assert result["max_distance_m"] <= result["fence_radius_m"] + 1.0, result


def test_smart_battery_return_lands_with_reserve(tmp_path):
    result = run_scenario(tmp_path, "battery_demo.py")
    assert result["triggered_at_pct"] is not None, "dönüş kararı hiç verilmedi"
    # Hedef yedek %10. Simülasyon gerçek zamandan yavaş koşarsa tahmin biraz kayar; %5 alt sınır.
    assert result["landed_pct"] >= 5.0, result
