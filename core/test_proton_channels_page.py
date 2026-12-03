import copy
import unittest

import proton_channels
import proton_channels_page


class ProtonChannelPageTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.entries = proton_channels.load()
        cls.page = proton_channels_page.render(cls.entries)

    def test_page_shell(self):
        self.assertTrue(self.page.startswith('<!doctype html>'))
        self.assertIn('<title>Протонные каналы — chem/lab</title>', self.page)
        self.assertIn('https://chemlab.korgoo.kg/proton-channels/', self.page)
        self.assertIn('Hv1', self.page)
        self.assertIn('id="proton-path"', self.page)
        self.assertIn('id="gate-toggle"', self.page)
        self.assertIn('id="voltage"', self.page)
        self.assertIn('id="pmf"', self.page)
        self.assertIn('id="channel-select"', self.page)
        self.assertIn('id="channel-name"', self.page)
        self.assertIn('id="channel-note"', self.page)
        self.assertIn('const CHANNELS', self.page)
        self.assertIn('Обобщённая протон-проводящая пора', self.page)
        self.assertEqual(self.page.count('<option'), len(self.entries))
        self.assertIn('Grotthuss', self.page)
        for token in ('%%DATA%%', '%%NAME%%', '%%VOLTAGE%%', '%%PH_IN%%', '%%PH_OUT%%'):
            self.assertNotIn(token, self.page)

    def test_defaults(self):
        self.assertIn('40 мВ', self.page)
        self.assertIn('7.2', self.page)
        self.assertIn('7.4', self.page)
        self.assertIn('1.5', self.page)

    def test_invalid_data_rejected(self):
        broken = copy.deepcopy(self.entries)
        broken[0]['pore_radius_a'] = 0
        with self.assertRaises(ValueError):
            proton_channels_page.render(broken)


if __name__ == '__main__':
    unittest.main()
