# Pre-registration: geofence benchmark under wind and command latency

This file fixes the research questions, hypotheses, metrics and analysis plan **before** any benchmark experiment is run. Its commit date is the record of that. Results will be reported against these hypotheses, whatever they show. Any later change to this plan will be made in a new commit with the reason stated.

Status: written 26 December 2026, no benchmark runs yet.

## Research question

On a real autopilot (PX4), under wind and command latency, how do representative geofence strategies from the literature compare in violation rate, maximum overshoot and mission efficiency?

- **RQ1 (wind):** How do violation rate and maximum overshoot change with wind speed and direction?
- **RQ2 (latency):** How strongly are offboard strategies affected as command latency grows?
- **RQ3 (trade-off):** How early, and how often unnecessarily, do the more conservative strategies intervene?

## Hypotheses

- **H1:** For strategies that ignore wind, overshoot grows with the wind component pointing out of the fence. A wind-aware buffer reduces this growth at the cost of intervening earlier.
- **H2:** For offboard strategies, overshoot grows roughly as speed × latency. PX4's built-in geofence, which runs onboard, is not affected by this latency.
- **H3:** A static buffer intervenes too early at low speed and too late at high speed. Speed-dependent (stopping-distance) strategies sit between these extremes.

## Strategies

| Code | Strategy | Based on |
|---|---|---|
| M0 | PX4 built-in geofence (post-breach action) | PX4 v1.18.0 documentation |
| M1 | Static buffer | Common practice; Torens et al. 2020 |
| M2 | Stopping distance | Balachandran et al. 2018; Cavanini et al. 2023 |
| M3 | Wind-aware buffer | Stevens & Atkins 2020; D'Souza et al. |

A control barrier function filter (Singletary et al. 2022) is out of scope for the first version. All offboard strategies brake the same way: reposition to the current position. Each strategy's parameters are tuned once, with the same budget and the same target (no violation in calm air), and then frozen.

## Main experiment

Straight-line approach towards a rectangular fence, perpendicular to the boundary, with the goal placed outside the fence.

| Variable | Levels |
|---|---|
| Approach speed | 3, 6, 10, 14 m/s |
| Wind speed | 0, 3, 6, 9 m/s (constant) |
| Wind direction | out of the fence, into the fence, crosswind |
| Command latency | 0, 100, 300, 500 ms (telemetry and commands) |

160 conditions (wind direction is not varied at 0 m/s) × 4 strategies × 10 repetitions = 6400 runs. A pilot of 30 repetitions on a few conditions checks whether 10 repetitions are enough. Approach angle (30°, 60°) and gusts are studied afterwards on selected conditions.

## Metrics

Computed from the simulator's ground-truth position and the PX4 flight logs.

- **Violation rate:** share of runs that cross the boundary; thresholds 0 m (strict) and 0.5 m (practical).
- **Maximum overshoot:** largest distance outside the boundary (0 if none).
- **Time outside:** total time spent beyond the boundary.
- **Stopping margin:** distance to the boundary where the vehicle stops (positive = inside).
- **Unnecessary interventions:** braking events in a separate scenario that flies parallel to the boundary.

## Analysis plan

- Violation rate: Wilson 95% confidence intervals.
- Maximum overshoot: median and interquartile range, bootstrap confidence intervals.
- Strategy comparisons: paired differences per condition with confidence intervals; Holm correction for multiple comparisons.
- H2: regression of overshoot on speed and latency for each strategy, compared with the speed × latency prediction.
- Every number and figure in the paper is produced by one analysis script from the raw results.

## Reproducibility

PX4 version, Docker image (`px4io/px4-sitl-gazebo:v1.18.0`), random seeds and the condition table are pinned in this repository. Raw results are published as CSV.
