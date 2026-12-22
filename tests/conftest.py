import os
import sys
from pathlib import Path

import pytest

# Testlerin proje kökündeki modülleri (geofence.py, geo.py) bulabilmesi için
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))


def pytest_collection_modifyitems(config, items):
    """Simülasyon testleri sadece SITL=1 verildiğinde çalışır; diğer zamanlarda atlanır."""
    if os.environ.get("SITL") == "1":
        return
    skip = pytest.mark.skip(reason="simülasyon gerekli: SITL=1 ile çalıştır")
    for item in items:
        if "sitl" in item.keywords:
            item.add_marker(skip)
