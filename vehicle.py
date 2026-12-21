"""PX4'e bağlanma ve uçuşa hazır olmayı bekleme."""
from mavsdk_grpc import System

# PX4, "Onboard" MAVLink kanalını UDP 14540 portuna gönderiyor
DEFAULT_ADDRESS = "udpin://0.0.0.0:14540"


async def connect(address: str = DEFAULT_ADDRESS, grpc_port: int = 50051) -> System:
    """Drone'a bağlanır ve konum tahmini oturana kadar bekler.

    MAVSDK her bağlantı için arka planda bir mavsdk_server başlatır ve onunla gRPC üzerinden konuşur.
    Aynı anda iki program çalışacaksa (örneğin panel + görev scripti) farklı gRPC portları gerekir.
    """
    drone = System(port=grpc_port)
    print("PX4'e bağlanılıyor...")
    await drone.connect(system_address=address)
    async for state in drone.core.connection_state():
        if state.is_connected:
            print("Bağlandı ✅")
            break

    # GPS ve sensörlerden konum tahmini oturmadan kalkış güvenli değil
    print("Konum tahmini bekleniyor...")
    async for health in drone.telemetry.health():
        if health.is_global_position_ok and health.is_home_position_ok:
            print("Konum hazır ✅")
            break
    return drone
