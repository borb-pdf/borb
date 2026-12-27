from borb.pdf.layout_element.shape.map_of_south_america import MapOfSouthAmerica
from tests.test_case import TestCase


class TestMapOfSouthAmericaSize(TestCase):

    def test_map_of_south_america_size(self) -> None:
        w, h = MapOfSouthAmerica().get_size(available_space=(2**64, 2**64))
        assert 0 <= w <= 100
        assert 0 <= h <= 100
        assert w in [98, 99, 100] or h in [98, 99, 100]
