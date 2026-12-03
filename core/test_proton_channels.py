import copy
import unittest

import proton_channels


class ProtonChannelTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.entries = proton_channels.load()
        cls.data = {entry['id']: entry for entry in cls.entries}

    def test_library(self):
        self.assertEqual(len(self.entries), 2)
        self.assertEqual(proton_channels.validate(self.entries), [])
        self.assertEqual(self.data['hv1']['selectivity'], 'H⁺')

    def test_thermal_and_equilibrium(self):
        self.assertAlmostEqual(proton_channels.thermal_mv(), 59.17, places=2)
        self.assertAlmostEqual(
            proton_channels.equilibrium_mv(7.2, 7.4), -11.8, places=1
        )
        self.assertAlmostEqual(
            proton_channels.driving_force_mv(40, 7.2, 7.4), 51.8, places=1
        )

    def test_direction_and_flux(self):
        self.assertEqual(proton_channels.direction(True, 20), 'outward')
        self.assertEqual(proton_channels.direction(True, -20), 'inward')
        self.assertEqual(proton_channels.direction(False, 20), 'none')
        self.assertEqual(proton_channels.flux_relative(True, -20), 20)
        self.assertEqual(proton_channels.flux_relative(False, -20), 0)

    def test_invalid_records(self):
        broken = copy.deepcopy(self.entries)
        broken[0]['pore_radius_a'] = 0
        self.assertTrue(proton_channels.validate(broken))
        broken = copy.deepcopy(self.entries)
        broken[0]['ph_in'] = 15
        self.assertTrue(proton_channels.validate(broken))
        broken = copy.deepcopy(self.entries)
        broken[0]['id'] = broken[1]['id']
        self.assertTrue(proton_channels.validate(broken))


if __name__ == '__main__':
    unittest.main()
