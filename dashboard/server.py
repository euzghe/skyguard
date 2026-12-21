"""Canlı telemetri paneli: MAVSDK telemetrisini WebSocket ile tarayıcıya aktarır.

Mimari:
- Her telemetri akışı (konum, batarya, mod...) ayrı bir görevde okunur ve ortak bir duruma yazılır.
- Tarayıcıya durum, akışların hızından bağımsız olarak saniyede 5 kez gönderilir.
  Telemetri saniyede onlarca mesaj üretebilir; arayüzün buna yetişmesi gerekmez (backpressure).
- Panel bir yer istasyonu (GCS) gibi davranır: PX4'ün GCS kanalına (UDP 14550) bağlanır.
  Böylece görev scriptleri 14540'ı kullanmaya devam edebilir, ikisi aynı anda çalışır.

Çalıştırma:  python -m dashboard.server   →   http://localhost:8080
"""
import asyncio
import json
import math
import time
from pathlib import Path

from aiohttp import WSMsgType, web

from geo import to_local
from vehicle import connect

GCS_ADDRESS = "udpin://0.0.0.0:14550"
GRPC_PORT = 50052  # görev scriptleri varsayılan 50051'i kullanıyor
BROADCAST_HZ = 5
FENCE = {"radius_m": 100, "max_altitude_m": 60}  # görev scriptleriyle aynı sınır
STATIC = Path(__file__).parent / "static"


class TelemetryState:
    def __init__(self) -> None:
        self.data: dict = {
            "connected": False,
            "home": None,
            "position": None,
            "heading_deg": 0.0,
            "speed_m_s": 0.0,
            "velocity": {"north_m_s": 0.0, "east_m_s": 0.0},
            "battery_pct": None,
            "flight_mode": None,
            "armed": False,
            "in_air": False,
            "distance_m": None,
            "fence": FENCE,
            "updated_at": None,
        }

    def touch(self) -> None:
        self.data["updated_at"] = time.time()


async def track(drone, state: TelemetryState) -> None:
    """Tüm telemetri akışlarını paralel olarak okur."""
    d = state.data

    async def home():
        async for h in drone.telemetry.home():
            d["home"] = {"lat": h.latitude_deg, "lon": h.longitude_deg}

    async def position():
        async for p in drone.telemetry.position():
            d["position"] = {"lat": p.latitude_deg, "lon": p.longitude_deg, "alt_m": p.relative_altitude_m}
            if d["home"]:
                n, e = to_local(d["home"]["lat"], d["home"]["lon"], p.latitude_deg, p.longitude_deg)
                d["distance_m"] = math.hypot(n, e)
            state.touch()

    async def heading():
        async for h in drone.telemetry.heading():
            d["heading_deg"] = h.heading_deg

    async def velocity():
        async for v in drone.telemetry.velocity_ned():
            d["speed_m_s"] = math.hypot(v.north_m_s, v.east_m_s)
            d["velocity"] = {"north_m_s": v.north_m_s, "east_m_s": v.east_m_s}

    async def battery():
        async for b in drone.telemetry.battery():
            d["battery_pct"] = b.remaining_percent

    async def flight_mode():
        async for m in drone.telemetry.flight_mode():
            d["flight_mode"] = m.name

    async def armed():
        async for a in drone.telemetry.armed():
            d["armed"] = a

    async def in_air():
        async for a in drone.telemetry.in_air():
            d["in_air"] = a

    await asyncio.gather(home(), position(), heading(), velocity(), battery(), flight_mode(), armed(), in_air())


async def broadcast(app: web.Application) -> None:
    state: TelemetryState = app["state"]
    while True:
        message = json.dumps(state.data)
        for ws in list(app["clients"]):
            try:
                await ws.send_str(message)
            except ConnectionError:
                app["clients"].discard(ws)
        await asyncio.sleep(1 / BROADCAST_HZ)


async def websocket_handler(request: web.Request) -> web.WebSocketResponse:
    ws = web.WebSocketResponse(heartbeat=10)
    await ws.prepare(request)
    request.app["clients"].add(ws)
    try:
        async for msg in ws:
            if msg.type == WSMsgType.ERROR:
                break
    finally:
        request.app["clients"].discard(ws)
    return ws


async def index(_: web.Request) -> web.FileResponse:
    # Geliştirme sırasında tarayıcı eski sayfayı önbellekten göstermesin
    return web.FileResponse(STATIC / "index.html", headers={"Cache-Control": "no-store"})


async def start_background(app: web.Application) -> None:
    async def run_telemetry():
        drone = await connect(GCS_ADDRESS, grpc_port=GRPC_PORT)
        app["state"].data["connected"] = True
        await track(drone, app["state"])

    app["tasks"] = [asyncio.create_task(run_telemetry()), asyncio.create_task(broadcast(app))]


async def stop_background(app: web.Application) -> None:
    for task in app["tasks"]:
        task.cancel()


def create_app() -> web.Application:
    app = web.Application()
    app["state"] = TelemetryState()
    app["clients"] = set()
    app.router.add_get("/", index)
    app.router.add_get("/ws", websocket_handler)
    app.on_startup.append(start_background)
    app.on_cleanup.append(stop_background)
    return app


if __name__ == "__main__":
    print("Panel: http://localhost:8080")
    web.run_app(create_app(), host="127.0.0.1", port=8080, print=None)
