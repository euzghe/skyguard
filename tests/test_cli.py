"""Uçuş öncesi geofence reddi drone'a bağlanmadan önce olur, bu yüzden simülasyon gerekmez."""
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def test_mission_outside_fence_is_rejected_before_connecting(tmp_path):
    result_file = tmp_path / "result.json"
    proc = subprocess.run(
        [sys.executable, "mission_flight.py", "--side", "150", "--result-json", str(result_file)],
        cwd=ROOT, capture_output=True, text=True, timeout=30,
    )
    assert proc.returncode == 1
    result = json.loads(result_file.read_text())
    assert result["accepted"] is False
    assert len(result["problems"]) == 3  # 150 m'lik karenin ev dışındaki üç köşesi
