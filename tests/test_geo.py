import pytest

from geo import offset, to_local

ZURICH = (47.397971, 8.546164)


@pytest.mark.parametrize("north, east", [(0, 0), (40, 0), (0, 40), (-120, 75), (500, -500)])
def test_to_local_reverses_offset(north, east):
    lat, lon = offset(*ZURICH, north, east)
    back_north, back_east = to_local(*ZURICH, lat, lon)
    assert back_north == pytest.approx(north, abs=0.01)
    assert back_east == pytest.approx(east, abs=0.01)


def test_one_degree_of_latitude_is_about_111_km():
    lat, _ = offset(0.0, 0.0, 111_195, 0)
    assert lat == pytest.approx(1.0, abs=1e-3)
