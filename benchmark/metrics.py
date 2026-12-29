"""Metrics for one benchmark run, as defined in docs/preregistration.md.

Input is the run's trajectory as (time_s, margin_m) samples, where margin_m is
the ground-truth distance to the fence boundary, positive inside. Ground truth
comes from the simulator, not from PX4's own position estimate.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Sequence

STRICT_THRESHOLD_M = 0.0
PRACTICAL_THRESHOLD_M = 0.5

Sample = tuple[float, float]  # (time_s, margin_m)


@dataclass(frozen=True)
class RunMetrics:
    violated_strict: bool
    violated_practical: bool
    max_overshoot_m: float  # 0 if the vehicle never left the fence
    time_outside_s: float
    stopping_margin_m: float  # margin at the end of the run; negative = stopped outside


def compute(samples: Sequence[Sample]) -> RunMetrics:
    if len(samples) < 2:
        raise ValueError("need at least two samples")
    times = [t for t, _ in samples]
    if any(b <= a for a, b in zip(times, times[1:])):
        raise ValueError("timestamps must be strictly increasing")

    margins = [m for _, m in samples]
    max_overshoot = max(0.0, -min(margins))

    # A sample counts as outside for the interval until the next sample.
    time_outside = sum(
        t_next - t
        for (t, m), (t_next, _) in zip(samples, samples[1:])
        if m < STRICT_THRESHOLD_M
    )

    return RunMetrics(
        violated_strict=max_overshoot > STRICT_THRESHOLD_M,
        violated_practical=max_overshoot > PRACTICAL_THRESHOLD_M,
        max_overshoot_m=max_overshoot,
        time_outside_s=time_outside,
        stopping_margin_m=margins[-1],
    )
