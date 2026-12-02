import unittest

import export_catalog


class CatalogExportTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalog = export_catalog.build()
        cls.items = cls.catalog['items']
        cls.by_id = {item['id']: item for item in cls.items}

    def test_export_has_all_layers_and_unique_ids(self):
        self.assertEqual(self.catalog['count'], 101)
        self.assertEqual(len(self.items), 101)
        self.assertEqual(len(self.by_id), 101)
        self.assertIn('elements', self.catalog)
        layers = {layer: 0 for layer in ('inorganic', 'organic', 'medicine')}
        for item in self.items:
            layers[item['layer']] += 1
        self.assertEqual(
            layers,
            {'inorganic': 43, 'organic': 53, 'medicine': 5},
        )

    def test_every_item_has_graph_and_derived_values(self):
        for item in self.items:
            self.assertTrue(item['formula'])
            self.assertGreater(item['mass'], 0)
            self.assertTrue(item['atoms'])
            self.assertIn(item['source'], {'molecule', 'medicine'})
            atom_ids = {atom['id'] for atom in item['atoms']}
            self.assertEqual(len(atom_ids), len(item['atoms']))
            for bond in item['bonds']:
                self.assertIn(bond['a'], atom_ids)
                self.assertIn(bond['b'], atom_ids)
                self.assertGreater(bond['order'], 0)
            for cycle in item['cycles']:
                self.assertTrue(set(cycle['atoms']) <= atom_ids)
                self.assertEqual(len(cycle['atoms']), cycle['size'])

    def test_reference_examples(self):
        water = self.by_id['water']
        self.assertEqual(water['formula'], 'H2O')
        self.assertEqual(water['mass'], 18.015)
        self.assertEqual(len(water['atoms']), 1)
        self.assertEqual(water['atoms'][0]['hydrogens'], 2)

        benzene = self.by_id['benzene']
        self.assertEqual(benzene['formula'], 'C6H6')
        self.assertEqual(len(benzene['cycles']), 1)
        self.assertEqual(benzene['cycles'][0]['size'], 6)
        self.assertTrue(benzene['cycles'][0]['aromatic'])

        aspirin = self.by_id['aspirin']
        self.assertEqual(aspirin['layer'], 'medicine')
        self.assertEqual(aspirin['formula'], 'C9H8O4')
        self.assertIn('note', aspirin)

    def test_element_metadata_covers_every_atom(self):
        symbols = {
            atom['element'] for item in self.items for atom in item['atoms']
        }
        self.assertEqual(set(self.catalog['elements']), symbols)
        hydrogen = self.catalog['elements']['H']
        self.assertEqual(hydrogen['atomic_mass'], 1.008)
        self.assertEqual(hydrogen['reference_isotope'], 1)
        self.assertEqual(hydrogen['shells'], [1])
        self.assertEqual(hydrogen['nuclear_charge'], 1)
        carbon = self.catalog['elements']['C']
        self.assertEqual(carbon['number'], 6)
        self.assertEqual(carbon['category'], 'nonmetal')
        self.assertEqual(carbon['category_ru'], 'неметаллы')

    def test_notes_are_carried_when_present(self):
        self.assertEqual(
            self.by_id['methane']['note'],
            'One carbon, four implicit hydrogens.',
        )


if __name__ == '__main__':
    unittest.main()
