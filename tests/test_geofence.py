from geofence import CylinderGeofence

FENCE = CylinderGeofence(radius_m=100, max_altitude_m=60)


def test_route_inside_is_safe():
    route = [(40, 0, 15), (40, 40, 15), (0, 40, 15), (0, 0, 15)]
    assert FENCE.violations(route) == []


def test_point_exactly_on_boundary_is_allowed():
    assert FENCE.violations([(100, 0, 60)]) == []


def test_point_too_far_is_rejected():
    problems = FENCE.violations([(10, 0, 15), (80, 80, 15)])  # ~113 m uzakta
    assert len(problems) == 1
    assert problems[0].startswith("Nokta 2")


def test_point_too_high_is_rejected():
    problems = FENCE.violations([(0, 0, 61)])
    assert problems == ["Nokta 1: irtifa 61 m (sınır 60 m)"]


def test_point_below_ground_is_rejected():
    assert len(FENCE.violations([(0, 0, -1)])) == 1


def test_all_problems_are_reported_not_only_the_first():
    problems = FENCE.violations([(200, 0, 15), (0, 0, 100)])
    assert len(problems) == 2
