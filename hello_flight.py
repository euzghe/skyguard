"""İlk uçuş: PX4'e bağlan, 10 metreye kalk, havada bekle, in."""
import asyncio

from mavsdk_grpc import System


async def print_altitude(drone: System) -> None:
    """Saniyede bir drone'un yerden yüksekliğini yazdırır.

    Akışı uyutmuyoruz: mesajlar sürekli okunur, sadece yazdırma seyreltilir.
    (Döngü içinde sleep kullanılırsa eski mesajlar birikir ve ekranda gecikmeli değer görünür.)
    """
    last_print = 0.0
    loop = asyncio.get_running_loop()
    async for position in drone.telemetry.position():
        if loop.time() - last_print >= 1.0:
            print(f"  irtifa: {position.relative_altitude_m:5.1f} m")
            last_print = loop.time()


async def main() -> None:
    drone = System()

    # PX4, "Onboard" MAVLink kanalını UDP 14540 portuna gönderiyor
    print("PX4'e bağlanılıyor...")
    await drone.connect(system_address="udpin://0.0.0.0:14540")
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

    await drone.action.set_takeoff_altitude(10.0)

    print("Motorlar çalıştırılıyor (arm)...")
    await drone.action.arm()

    print("Kalkış! 🚁")
    await drone.action.takeoff()

    altitude_task = asyncio.create_task(print_altitude(drone))
    await asyncio.sleep(20)

    print("İniş...")
    await drone.action.land()

    # Yere değene kadar bekle
    async for in_air in drone.telemetry.in_air():
        if not in_air:
            break

    altitude_task.cancel()
    print("İndi ✅")


if __name__ == "__main__":
    asyncio.run(main())
