import unittest
import sys
import types

sys.modules.setdefault("serial", types.ModuleType("serial"))
from services.input.gps_service import GPSService


class GPSServiceTest(unittest.TestCase):
    def setUp(self):
        self.gps = GPSService()

    def test_parse_valid_gprmc_sentence(self):
        sentence = (
            "$GPRMC,123519,A,4807.038,N,01131.000,E,"
            "022.4,084.4,230394,003.1,W*6A"
        )

        lat, lon, speed_kmh = self.gps._parse_gprmc(sentence)

        self.assertAlmostEqual(lat, 48.1173, places=4)
        self.assertAlmostEqual(lon, 11.5167, places=4)
        self.assertAlmostEqual(speed_kmh, 41.4848, places=4)

    def test_parse_invalid_status_returns_empty_values(self):
        sentence = (
            "$GPRMC,123519,V,4807.038,N,01131.000,E,"
            "022.4,084.4,230394,003.1,W*6A"
        )

        lat, lon, speed_kmh = self.gps._parse_gprmc(sentence)

        self.assertIsNone(lat)
        self.assertIsNone(lon)
        self.assertIsNone(speed_kmh)

    def test_convert_south_and_west_coordinates_to_negative_decimal(self):
        lat = self.gps._convert_to_decimal("3456.000", "S", is_lat=True)
        lon = self.gps._convert_to_decimal("05610.000", "W", is_lat=False)

        self.assertLess(lat, 0)
        self.assertLess(lon, 0)
        self.assertAlmostEqual(lat, -34.9333, places=4)
        self.assertAlmostEqual(lon, -56.1667, places=4)


if __name__ == "__main__":
    unittest.main()
