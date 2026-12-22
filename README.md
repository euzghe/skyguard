# SkyGuard

[![CI](https://github.com/euzghe/skyguard/actions/workflows/ci.yml/badge.svg)](https://github.com/euzghe/skyguard/actions/workflows/ci.yml)

Mission planning and a safety layer for PX4 drones, developed and tested in simulation (PX4 SITL + Gazebo).

SkyGuard talks to the PX4 autopilot over MAVLink. It plans missions, rejects unsafe ones before take-off, and watches the drone during flight so it can stop and bring it home before it leaves its allowed area.

![Live dashboard during return-to-launch: the nose points west (heading 287°) while the drone actually moves south (track 180°)](docs/dashboard.png)

## Results: catching a geofence breach

A faulty command sends the drone 150 m north while the fence radius is 100 m (`breach_demo.py`). The same scenario was flown three times:

| Strategy | Intervened at | Farthest point | Overshoot |
|---|---|---|---|
| Reactive, PX4 `HOLD` command | 100.0 m | 150.0 m | **50 m** |
| Reactive, brake at current position | 100.1 m | ~106.6 m | **~6.6 m** |
| **Predictive**, brake at current position | 92.5 m | 99.0 m | **0 m** |

Two lessons from the measurements:

1. **The command matters more than the physics.** My first guess for the 50 m overshoot was braking distance, but telemetry showed the drone flying at only 5 m/s (≈ 7.5 m to stop). The real cause: in PX4, `goto_location` is a *reposition* inside HOLD mode, so sending HOLD again changed nothing and the drone kept flying to its old target. Braking by repositioning to the current position fixed it.
2. **Predict instead of react.** The predictive monitor intervenes when `distance + stopping_distance(outward speed) ≥ radius`. The measured stop (6.6 m) was slightly shorter than the model (7.5 m), so the model errs on the safe side.

## Results: when the ground link is lost

Both checks above run on the ground. If the radio link drops or the ground software crashes, they can no longer reach the drone. So the same fence is also uploaded to PX4 itself (`onboard_fence.py`: an inclusion circle plus `GF_MAX_VER_DIST`, breach action RTL). `link_loss_demo.py` sends the drone 150 m north and then exits, leaving no ground software in the loop; the outcome is watched on the dashboard, which listens on the separate GCS link.

| Mode | What happens | Result |
|---|---|---|
| `--mode none` | No fence on the drone | Flies to 150 m and hovers outside the fence |
| `--mode reject` | Fence uploaded before the command | PX4 refuses the target: `Reposition is outside the emergency geofence` |
| `--mode inflight` | Fence arrives mid-flight (a temporary flight restriction), then the link is cut | PX4 detects the breach on its own, holds for 5 s, then returns home; stops roughly 20 m past the fence |

<p>
  <img src="docs/link-loss-no-fence.png" width="49%" alt="No onboard fence: the drone hovers 150 m from home, outside the fence">
  <img src="docs/link-loss-inflight.png" width="49%" alt="Onboard fence: PX4 turns the drone back on its own after the link is lost">
</p>

**The layers complement each other.** The ground monitor is precise (predictive, 0 m overshoot) but needs the link. The onboard fence is coarser (reactive, plus PX4's default 5 s hold before a failsafe action so a pilot can take over) but works with no link at all. One gives performance, the other gives a guarantee.

## Results: smart low-battery return

A fixed threshold ("return at 20 %") is either too early (drone near home) or too late (drone far away). SkyGuard recomputes the return cost continuously (`battery_demo.py`: the drone hovers 80 m away while the simulated battery drains):

```
time_home = distance / cruise_speed + altitude / descent_speed + overhead
cost      = time_home × drain_rate
return when  battery − cost ≤ reserve (10 %)
```

| Metric | Predicted | Measured |
|---|---|---|
| Return flight time | 51 s | 49 s |
| Battery at touchdown | 10 % (reserve) | **11 %** |

The drain rate is a least-squares slope over the last 20 s. Battery is reported in 1 % steps, so a short window made the estimate jump around (quantization noise); a longer window plus taking the **highest** of the last five estimates keeps the decision conservative.

Two measurement pitfalls worth knowing: the PX4 simulated battery refills when the motors stop, so the touchdown value must be the last reading *before* landing; and the simulator drains at a constant rate, while a real battery drains faster under load (climbing, wind) and sags in voltage, so the drain-rate estimate would need a load model on real hardware.

## How it works

**Defense in depth**, three independent layers:

- **Pre-flight check** (`geofence.py`): every waypoint must lie inside a cylinder around home (radius + max altitude). Checking waypoints is enough because the cylinder is convex: a straight segment between two inside points stays inside, and home is the centre, so the return path is safe too.
- **In-flight monitor** (`monitor.py`): consumes position and velocity streams. Only the *outward* component of velocity counts (a drone flying along the fence is not at risk). On a predicted breach it brakes, waits until the drone has stopped, then commands return-to-launch.

- **Onboard fence** (`onboard_fence.py`): the same cylinder uploaded to PX4, which rejects out-of-fence commands and returns home on a breach even without a ground link.

Stopping distance: `v · t_reaction + v² / (2a)` with `t_reaction = 0.5 s`, `a = 2.5 m/s²`.

## Tested on every push

GitHub Actions runs two jobs (`.github/workflows/ci.yml`):

1. **Unit tests**: geometry, geofence, braking and battery models, and the pre-flight rejection of an out-of-fence mission.
2. **Flight scenarios**: starts PX4 SITL with Gazebo Harmonic in a container (`px4io/px4-sitl-gazebo:v1.18.0`, headless, pinned version for reproducible runs), then flies the scenarios and checks the measured results:

| Test | Asserts |
|---|---|
| `test_square_mission_completes` | the waypoint mission is uploaded, flown and landed |
| `test_predictive_monitor_keeps_drone_inside_fence` | farthest point ≤ fence radius + 1 m |
| `test_smart_battery_return_lands_with_reserve` | the return is triggered and the drone lands with ≥ 5 % charge |

Each scenario runs as its own process and writes its result to a JSON file, so every test starts its own MAVSDK server and no state leaks between tests. Run them locally against a running simulation with `SITL=1 pytest -m sitl -v` (about 5 minutes).

## Live dashboard

`python -m dashboard.server` → http://localhost:8080

- Map (Leaflet + OpenStreetMap) with home, geofence, 80 % warning ring, flight trail and the drone as an arrow rotated to its **heading**
- A dashed line shows where the drone will be in 5 s at its current velocity, i.e. its **track**. A multicopter can fly in any direction regardless of where its nose points; during return-to-launch it starts moving home while still turning (in the screenshot: heading 287°, track 180°)
- Altitude, speed, distance and battery bars turn yellow/red near their limits
- Link badge (*Live / Stale telemetry / Disconnected*): telemetry older than 2 s is flagged so the operator never trusts frozen data

Architecture: the dashboard connects as a ground station on PX4's GCS link (UDP 14550), so it runs side by side with the mission scripts on the API link (UDP 14540). Each telemetry stream is read in its own task into a shared state; the browser receives snapshots over WebSocket at a fixed 5 Hz, decoupled from the telemetry rate.

## Project layout

| File | Purpose |
|---|---|
| `vehicle.py` | Connect to PX4 and wait for a valid position estimate |
| `geo.py` | Metres north/east ↔ latitude/longitude (flat-earth approximation, `cos(lat)` correction) |
| `geofence.py` | Cylinder geofence, stopping distance, outward speed |
| `monitor.py` | In-flight geofence monitor (reactive or predictive) |
| `hello_flight.py` | First flight: take off to 10 m, hover, land |
| `mission_flight.py` | Square mission with pre-flight geofence check (`--side 70` passes, `--side 71` is rejected) |
| `breach_demo.py` | Geofence breach scenario (`--reactive` for comparison) |
| `onboard_fence.py` | Uploads the geofence to PX4 (works without a ground link) |
| `link_loss_demo.py` | Link-loss scenarios: `--mode none / reject / inflight` |
| `sim_battery.py` | Sets and resets the simulated battery so experiments do not leak into each other |
| `battery.py` | Drain-rate estimate and return-cost model |
| `battery_monitor.py` | In-flight battery monitor, triggers return-to-launch just in time |
| `battery_demo.py` | Smart low-battery return scenario |
| `tests/` | Unit tests; `tests/sitl/` flight scenarios against PX4 SITL |
| `results.py` | Demos write their measured results to JSON for the tests |
| `scripts/prepare_sim.py` | Waits for PX4 and resets parameters before the flight tests |
| `dashboard/` | Live telemetry dashboard (aiohttp + WebSocket server, Leaflet map) |
| `scripts/sim.sh` | Starts PX4 SITL + Gazebo with the x500 quadcopter |
| `scripts/gui.sh` | Opens the Gazebo GUI and connects it to the running simulation |

## Running

Requirements: [PX4-Autopilot](https://github.com/PX4/PX4-Autopilot) with Gazebo (see the [PX4 macOS/Linux setup](https://docs.px4.io/main/en/dev_setup/getting_started.html)), Python 3.10+.

```bash
# 1. Simulator (terminal 1)
./scripts/sim.sh                      # expects PX4 in ~/dev/PX4-Autopilot (override with PX4_DIR)
# in the pxh> console, allow arming without a ground station (simulation only):
param set NAV_DLL_ACT 0

# 2. SkyGuard (terminal 2)
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
pytest
python mission_flight.py --side 60
python breach_demo.py
python battery_demo.py
python link_loss_demo.py --mode inflight   # watch it on the dashboard

# 3. Dashboard (terminal 3, can run alongside the scripts)
python -m dashboard.server          # http://localhost:8080
```

## Roadmap

- [x] MAVLink connection, take-off and landing
- [x] Waypoint missions
- [x] Pre-flight geofence check
- [x] Predictive in-flight geofence monitor
- [x] Smart low-battery return (distance-aware threshold)
- [x] Onboard geofence for link loss
- [x] Live telemetry dashboard (map, fence, heading vs track, altitude, battery)
- [x] Automated SITL flight tests in CI

## Built with

PX4 · Gazebo Harmonic · MAVLink · MAVSDK (mavsdk-grpc) · Python asyncio · aiohttp · WebSocket · Leaflet · pytest
