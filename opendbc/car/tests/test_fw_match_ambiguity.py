import unittest
from types import SimpleNamespace
from unittest.mock import patch

from opendbc.car.fw_versions import match_fw_to_car
from opendbc.car.structs import CarParams


class TestFirmwareMatchAmbiguity(unittest.TestCase):
  def test_id4_shared_radar(self):
    fw = [
      CarParams.CarFw(ecu=CarParams.Ecu.fwdCamera, address=0x74f, brand="volkswagen", logging=True,
                      fwVersion=b'\xf1\x871EA980654L \xf1\x895332'),
      CarParams.CarFw(ecu=CarParams.Ecu.fwdRadar, address=0x757, brand="volkswagen",
                      fwVersion=b'\xf1\x871EA907572H \xf1\x890234'),
    ]
    vin = "WVGZZZE2ZMP000000"  # synthetic VIN with the observed WMI and chassis code
    self.assertEqual(match_fw_to_car(fw, vin, log=False), (False, {"VOLKSWAGEN_ID4_MK1"}))
    exact, ambiguous = match_fw_to_car(fw, vin, allow_fuzzy=False, log=False)
    self.assertTrue(exact)
    self.assertEqual(ambiguous, {"VOLKSWAGEN_ID4_MK1", "CUPRA_BORN_MK1"})
    self.assertEqual(match_fw_to_car(fw, "00000000000000000", log=False), (True, ambiguous))

  def test_intersection_and_flags(self):
    config = SimpleNamespace(match_fw_to_car_fuzzy=None)
    with patch("opendbc.car.fw_versions.VERSIONS", {"test": {}}), \
         patch("opendbc.car.fw_versions.FW_QUERY_CONFIGS", {"test": config}), \
         patch("opendbc.car.fw_versions.match_fw_to_car_exact") as exact, \
         patch("opendbc.car.fw_versions.match_fw_to_car_fuzzy") as fuzzy:
      exact.return_value = {"A", "B"}
      for fuzzy_result, expected in (({"A"}, (False, {"A"})), ({"C"}, (True, {"A", "B"})),
                                     ({"A", "B"}, (True, {"A", "B"})), (set(), (True, {"A", "B"}))):
        with self.subTest(fuzzy_result=fuzzy_result):
          fuzzy.return_value = fuzzy_result
          self.assertEqual(match_fw_to_car([], "", log=False), expected)
      fuzzy.return_value = {"A"}
      self.assertEqual(match_fw_to_car([], "", allow_fuzzy=False, log=False), (True, {"A", "B"}))
      exact.return_value = {"B"}
      self.assertEqual(match_fw_to_car([], "", log=False), (True, {"B"}))


if __name__ == "__main__":
  unittest.main()
