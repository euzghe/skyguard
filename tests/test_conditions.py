from benchmark.conditions import (
    STRATEGIES,
    Run,
    main_conditions,
    main_runs,
)


def test_condition_count_matches_preregistration():
    # 4 speeds x 4 latencies x (1 no-wind case + 3 wind speeds x 3 directions)
    assert len(main_conditions()) == 4 * 4 * (1 + 3 * 3) == 160


def test_run_count_matches_preregistration():
    assert len(main_runs()) == 160 * len(STRATEGIES) * 10 == 6400


def test_no_wind_has_no_direction():
    for c in main_conditions():
        if c.wind_speed_mps == 0:
            assert c.wind_direction == "none"
        else:
            assert c.wind_direction in {"outward", "inward", "cross"}


def test_ids_and_seeds_are_unique():
    runs = main_runs()
    assert len({r.id for r in runs}) == len(runs)
    assert len({r.seed for r in runs}) == len(runs)


def test_seed_is_stable_for_the_same_run():
    run = main_runs()[42]
    again = Run(run.condition, run.strategy, run.repetition)
    assert again.seed == run.seed
