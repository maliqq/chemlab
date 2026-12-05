import json
import unittest
from pathlib import Path

import export_catalog


class AdmeDataTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = json.loads((Path(__file__).resolve().parent / 'adme-data.json').read_text())

    def test_all_molecules_have_adme(self):
        catalog = export_catalog.build()
        self.assertEqual(len(self.data), 101)
        for item in catalog['items']:
            adme = item.get('adme')
            self.assertIsNotNone(adme, item['id'])
            for key in ('mw', 'clogp', 'hbd', 'hba', 'tpsa', 'rotatable_bonds', 'lipinski_pass'):
                self.assertIn(key, adme, item['id'])

    def test_aspirin_descriptors(self):
        aspirin = self.data['aspirin']
        self.assertAlmostEqual(aspirin['mw'], 180.159, delta=0.01)
        self.assertAlmostEqual(aspirin['clogp'], 1.31, delta=0.01)
        self.assertEqual((aspirin['hbd'], aspirin['hba']), (1, 3))
        self.assertAlmostEqual(aspirin['tpsa'], 63.6, delta=0.1)
        self.assertEqual(aspirin['rotatable_bonds'], 2)
        self.assertTrue(aspirin['lipinski_pass'])


if __name__ == '__main__':
    unittest.main()
