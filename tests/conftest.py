# Testlerin proje kökündeki modülleri (geofence.py, geo.py) bulabilmesi için
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
