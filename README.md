# SkyGuard

Mission planning and a safety layer for PX4 drones, developed and tested in simulation (PX4 SITL + Gazebo).

SkyGuard talks to the PX4 autopilot over MAVLink. It plans missions, rejects unsafe ones before take-off, and watches the drone during flight so it can stop and bring it home before it leaves its allowed area.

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

**Defense in depth**, two independent layers:

- **Pre-flight check** (`geofence.py`): every waypoint must lie inside a cylinder around home (radius + max altitude). Checking waypoints is enough because the cylinder is convex: a straight segment between two inside points stays inside, and home is the centre, so the return path is safe too.
- **In-flight monitor** (`monitor.py`): consumes position and velocity streams. Only the *outward* component of velocity counts (a drone flying along the fence is not at risk). On a predicted breach it brakes, waits until the drone has stopped, then commands return-to-launch.

Stopping distance: `v · t_reaction + v² / (2a)` with `t_reaction = 0.5 s`, `a = 2.5 m/s²`.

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
| `battery.py` | Drain-rate estimate and return-cost model |
| `battery_monitor.py` | In-flight battery monitor, triggers return-to-launch just in time |
| `battery_demo.py` | Smart low-battery return scenario |
| `tests/` | Unit tests for geometry, geofence, braking and battery model (pytest) |
| `scripts/sim.sh` | Starts PX4 SITL + Gazebo with the x500 quadcopter |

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
```

## Roadmap

- [x] MAVLink connection, take-off and landing
- [x] Waypoint missions
- [x] Pre-flight geofence check
- [x] Predictive in-flight geofence monitor
- [x] Smart low-battery return (distance-aware threshold)
- [ ] Link-loss behaviour
- [ ] Live telemetry dashboard (map, fence, altitude, battery)
- [ ] Automated SITL flight tests in CI

## Built with

PX4 · Gazebo Harmonic · MAVLink · MAVSDK (mavsdk-grpc) · Python asyncio · pytest
