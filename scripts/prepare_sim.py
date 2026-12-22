"""Simülasyonu testlere hazırlar: bağlantıyı bekler ve deneyleri bozabilecek ayarları sıfırlar.

CI'da PX4 konteyneri başladıktan sonra, testlerden önce bir kez çalıştırılır.
"""
import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import onboard_fence  # noqa: E402
import sim_battery  # noqa: E402
from vehicle import connect  # noqa: E402

TIMEOUT_S = 300  # konteynerin açılıp GPS konumunun oturması CI'da birkaç dakika sürebilir


async def prepare() -> None:
    drone = await connect()
    # Yer istasyonu olmadan kalkışa izin ver (sadece simülasyon)
    await drone.param.set_param_int("NAV_DLL_ACT", 0)
    await sim_battery.reset(drone)
    await onboard_fence.remove(drone)
    print("Simülasyon testlere hazır ✅")


if __name__ == "__main__":
    asyncio.run(asyncio.wait_for(prepare(), TIMEOUT_S))
