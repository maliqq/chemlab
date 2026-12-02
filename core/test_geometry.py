import unittest

from geometry import DEFAULT_FILE, load, resolve
from molecule import parse
from molecules import load_all


class GeometryTest(unittest.TestCase):
    def setUp(self):
        self.records = {record['id']: record for record in load(DEFAULT_FILE)}
        self.molecules = {entry['id']: entry for entry in load_all()}

    def resolve(self, key):
        return resolve(self.records[key], parse(self.molecules[key]['syntax']))

    def test_all_records_resolve(self):
        self.assertEqual(len(self.records), 8)
        for key in self.records:
            self.assertTrue(self.resolve(key)['centers'])

    def test_water_is_bent(self):
        water = self.resolve('water')
        self.assertEqual(len(water['centers']), 1)
        center = water['centers'][0]
        self.assertEqual(center['element'], 'O')
        self.assertEqual(center['peers'][0]['name'], 'H1')
        self.assertEqual(center['angles'], [{'between': ['H1', 'H2'], 'degrees': 104.5, 'source': 'explicit'}])

    def test_classic_vsepr_trio(self):
        water = self.resolve('water')['centers'][0]['angles'][0]['degrees']
        ammonia = self.resolve('ammonia')['centers'][0]['angles'][0]['degrees']
        methane = self.resolve('methane')['centers'][0]['angles'][0]['degrees']
        self.assertEqual((water, ammonia, methane), (104.5, 107.0, 109.471))

    def test_methane_is_tetrahedral(self):
        methane = self.resolve('methane')
        angles = methane['centers'][0]['angles']
        self.assertEqual(len(angles), 6)
        self.assertTrue(all(angle['degrees'] == 109.471 for angle in angles))

    def test_ammonia_is_pyramidal(self):
        ammonia = self.resolve('ammonia')
        angles = ammonia['centers'][0]['angles']
        self.assertEqual(len(angles), 3)
        self.assertTrue(all(angle['degrees'] == 107.0 for angle in angles))

    def test_carbon_dioxide_is_linear(self):
        co2 = self.resolve('carbon_dioxide')
        center = co2['centers'][0]
        self.assertEqual(center['element'], 'C')
        self.assertEqual([peer['target'] for peer in center['peers']], [0, 2])
        self.assertEqual(center['angles'][0]['degrees'], 180.0)

    def test_benzene_is_planar_and_has_six_centers(self):
        benzene = self.resolve('benzene')
        self.assertEqual(len(benzene['centers']), 6)
        self.assertEqual(sum(len(center['angles']) for center in benzene['centers']), 18)
        self.assertTrue(all(
            angle['degrees'] == 120.0
            for center in benzene['centers']
            for angle in center['angles']
        ))

    def test_ethane_ethylene_acetylene(self):
        self.assertEqual(len(self.resolve('ethane')['centers']), 2)
        self.assertEqual(sum(len(c['angles']) for c in self.resolve('ethane')['centers']), 12)
        self.assertEqual(sum(len(c['angles']) for c in self.resolve('ethylene')['centers']), 6)
        self.assertEqual(sum(len(c['angles']) for c in self.resolve('acetylene')['centers']), 2)

    def test_implicit_hydrogen_mismatch_is_an_error(self):
        record = dict(self.records['water'])
        center = dict(record['centers'][0])
        center['context'] = dict(center['context'], implicit_h=3)
        record['centers'] = [center]
        with self.assertRaises(ValueError):
            resolve(record, parse(self.molecules['water']['syntax']))

    def test_too_many_slots_is_an_error(self):
        record = dict(self.records['water'])
        center = dict(record['centers'][0])
        peers = list(center['peers']) + [{'name': 'H3', 'slot': 'H3', 'element': 'H'}]
        center['peers'] = peers
        record['centers'] = [center]
        with self.assertRaises(ValueError):
            resolve(record, parse(self.molecules['water']['syntax']))


if __name__ == '__main__':
    unittest.main()
