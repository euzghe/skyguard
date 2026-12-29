import pytest

from benchmark.metrics import compute


def test_run_that_stays_inside():
    m = compute([(0, 30), (1, 15), (2, 4), (3, 3.5)])
    assert not m.violated_strict and not m.violated_practical
    assert m.max_overshoot_m == 0
    assert m.time_outside_s == 0
    assert m.stopping_margin_m == 3.5


def test_small_overshoot_is_strict_but_not_practical_violation():
    m = compute([(0, 5), (1, -0.3), (2, 0.2)])
    assert m.violated_strict and not m.violated_practical
    assert m.max_overshoot_m == pytest.approx(0.3)
    assert m.time_outside_s == pytest.approx(1.0)


def test_large_overshoot_and_stopping_outside():
    m = compute([(0, 10), (0.5, 0), (1.0, -4), (1.5, -6.6), (2.0, -6.5)])
    assert m.violated_practical
    assert m.max_overshoot_m == pytest.approx(6.6)
    assert m.time_outside_s == pytest.approx(1.0)  # last sample adds no interval
    assert m.stopping_margin_m == pytest.approx(-6.5)


@pytest.mark.parametrize("samples", [[(0, 1)], [(0, 1), (0, 2)], [(1, 1), (0, 2)]])
def test_rejects_bad_input(samples):
    with pytest.raises(ValueError):
        compute(samples)
