from borb.pdf.layout_element.shape.map_of_oceania import MapOfOceania
from tests.test_case import TestCase


class TestMapOfOceaniaSize(TestCase):

    def test_map_of_oceania_size(self) -> None:
        w, h = MapOfOceania().get_size(available_space=(2**64, 2**64))
        assert 0 <= w <= 100
        assert 0 <= h <= 100
        assert w in [98, 99, 100] or h in [98, 99, 100]
