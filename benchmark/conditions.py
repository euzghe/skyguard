"""Condition table for the main geofence benchmark experiment.

The levels below are the ones fixed in docs/preregistration.md. Each run is
identified by (condition, strategy, repetition), and its random seed is derived
from that identity so any single run can be repeated on its own.
"""

from __future__ import annotations

import hashlib
import itertools
from dataclasses import asdict, dataclass

APPROACH_SPEEDS_MPS = (3.0, 6.0, 10.0, 14.0)
WIND_SPEEDS_MPS = (0.0, 3.0, 6.0, 9.0)
WIND_DIRECTIONS = ("outward", "inward", "cross")
LATENCIES_MS = (0, 100, 300, 500)
STRATEGIES = ("M0_px4_builtin", "M1_static_buffer", "M2_stopping_distance", "M3_wind_aware")
REPETITIONS = 10


@dataclass(frozen=True)
class Condition:
    approach_speed_mps: float
    wind_speed_mps: float
    wind_direction: str  # "none" when there is no wind
    latency_ms: int

    @property
    def id(self) -> str:
        return (
            f"v{self.approach_speed_mps:g}_w{self.wind_speed_mps:g}"
            f"_{self.wind_direction}_d{self.latency_ms}"
        )


@dataclass(frozen=True)
class Run:
    condition: Condition
    strategy: str
    repetition: int

    @property
    def id(self) -> str:
        return f"{self.condition.id}_{self.strategy}_r{self.repetition}"

    @property
    def seed(self) -> int:
        """Stable 32-bit seed derived from the run id."""
        digest = hashlib.sha256(self.id.encode()).digest()
        return int.from_bytes(digest[:4], "big")

    def as_row(self) -> dict:
        row = asdict(self.condition)
        row.update(run_id=self.id, strategy=self.strategy,
                   repetition=self.repetition, seed=self.seed)
        return row


def main_conditions() -> list[Condition]:
    """All conditions of the main experiment.

    Wind direction has no meaning without wind, so the zero-wind case appears
    once per speed and latency instead of once per direction.
    """
    conditions = []
    for speed, wind, latency in itertools.product(
        APPROACH_SPEEDS_MPS, WIND_SPEEDS_MPS, LATENCIES_MS
    ):
        directions = ("none",) if wind == 0 else WIND_DIRECTIONS
        for direction in directions:
            conditions.append(Condition(speed, wind, direction, latency))
    return conditions


def main_runs(strategies=STRATEGIES, repetitions=REPETITIONS) -> list[Run]:
    return [
        Run(condition, strategy, rep)
        for condition in main_conditions()
        for strategy in strategies
        for rep in range(1, repetitions + 1)
    ]


if __name__ == "__main__":
    import csv
    import sys

    runs = main_runs()
    writer = csv.DictWriter(sys.stdout, fieldnames=list(runs[0].as_row()))
    writer.writeheader()
    for run in runs:
        writer.writerow(run.as_row())
