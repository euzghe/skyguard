"""Geofence strategies compared in the benchmark (see docs/preregistration.md).

Every offboard strategy answers the same question once per control step:
"given where the vehicle is and how it moves, must it brake now?"
Braking itself is identical for all of them (reposition to the current
position), so differences in the results come only from this decision.

M0 (PX4's built-in geofence) runs inside the autopilot, so offboard it never
brakes; PX4 reacts on its own after the breach.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol

from geofence import stopping_distance


@dataclass(frozen=True)
class FenceState:
    """What a strategy sees at one control step.

    margin_m: distance to the boundary, positive inside the fence.
    outward_speed_mps: velocity component pointing out of the fence (<= 0 when moving away from it).
    outward_wind_mps: wind component pointing out of the fence, as estimated
        (true value or PX4's own estimate, depending on the experiment).
    """

    margin_m: float
    outward_speed_mps: float
    outward_wind_mps: float = 0.0


class Strategy(Protocol):
    code: str

    def must_brake(self, state: FenceState) -> bool: ...


@dataclass(frozen=True)
class PX4Builtin:
    """M0: no offboard action; PX4's own geofence handles the breach."""

    code: str = "M0_px4_builtin"

    def must_brake(self, state: FenceState) -> bool:
        return False


@dataclass(frozen=True)
class StaticBuffer:
    """M1: brake once the vehicle is closer than a fixed distance to the boundary."""

    buffer_m: float = 10.0
    code: str = "M1_static_buffer"

    def must_brake(self, state: FenceState) -> bool:
        return state.outward_speed_mps > 0 and state.margin_m <= self.buffer_m


@dataclass(frozen=True)
class StoppingDistance:
    """M2: brake when the remaining margin no longer covers the stopping distance.

    Same idea as the warning distance of Balachandran et al. (2018) and the
    deceleration-based limit of Cavanini et al. (2023): reaction distance v*t
    plus braking distance v^2/(2a), with v the outward speed only.
    """

    reaction_s: float = 0.5
    decel_mps2: float = 2.5
    code: str = "M2_stopping_distance"

    def required_margin(self, state: FenceState) -> float:
        return stopping_distance(state.outward_speed_mps, self.reaction_s, self.decel_mps2)

    def must_brake(self, state: FenceState) -> bool:
        return state.outward_speed_mps > 0 and state.margin_m <= self.required_margin(state)


@dataclass(frozen=True)
class WindAware(StoppingDistance):
    """M3: stopping distance plus the drift caused by outward wind while stopping.

    Provisional model in the spirit of Stevens & Atkins (2020) and D'Souza et
    al.: during the reaction time and the braking time (v/a) an outward wind
    w adds about w * (t + v/a) metres. Inward wind is not credited, so the
    margin is never smaller than M2's. To be checked against the papers'
    equations before the main experiment.
    """

    code: str = "M3_wind_aware"

    def required_margin(self, state: FenceState) -> float:
        base = super().required_margin(state)
        wind = max(0.0, state.outward_wind_mps)
        stop_time = self.reaction_s + max(0.0, state.outward_speed_mps) / self.decel_mps2
        return base + wind * stop_time


ALL = (PX4Builtin(), StaticBuffer(), StoppingDistance(), WindAware())
