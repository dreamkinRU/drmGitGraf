import unittest
from drmgitgraf.flow import forecast_requests

class CIAB_C(unittest.TestCase):
    def test_depth_four_forecast(self):
        self.assertEqual(len(forecast_requests(4)), 4)
