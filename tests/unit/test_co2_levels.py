import sys
import types
import unittest


class CO2LevelsTest(unittest.TestCase):
    def test_get_level_boundaries(self):
        fake_smbus2 = types.ModuleType("smbus2")
        fake_smbus2.SMBus = object
        sys.modules.setdefault("smbus2", fake_smbus2)

        from services.input.co2_service import CO2Service

        service = CO2Service.__new__(CO2Service)

        cases = [
            (0, "NORMAL"),
            (999, "NORMAL"),
            (1000, "MODERADO"),
            (1499, "MODERADO"),
            (1500, "ALTO"),
            (2499, "ALTO"),
            (2500, "CRITICO"),
        ]

        for ppm, expected_level in cases:
            with self.subTest(ppm=ppm):
                self.assertEqual(service._get_level(ppm), expected_level)

    def test_get_severity_from_level(self):
        fake_smbus2 = types.ModuleType("smbus2")
        fake_smbus2.SMBus = object
        sys.modules.setdefault("smbus2", fake_smbus2)

        from services.input.co2_service import CO2Service

        service = CO2Service.__new__(CO2Service)

        self.assertEqual(service.get_severity("NORMAL"), "L")
        self.assertEqual(service.get_severity("MODERADO"), "M")
        self.assertEqual(service.get_severity("ALTO"), "M")
        self.assertEqual(service.get_severity("CRITICO"), "H")


if __name__ == "__main__":
    unittest.main()
