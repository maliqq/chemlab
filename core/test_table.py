import copy
import unittest

import elements as element_table
import table


class PeriodicTableLayoutTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.document = element_table.load()
        cls.grid = table.layout(cls.document)
        cls.by_number = {element['number']: element for element in cls.document['elements']}
        cls.element_cells = [
            cell for row in cls.grid for cell in row
            if cell is not None and cell['kind'] == 'element'
        ]

    def test_grid_is_eighteen_columns_by_ten_rows(self):
        self.assertEqual(len(self.grid), table.ROWS)
        self.assertTrue(all(len(row) == table.COLUMNS for row in self.grid))
        self.assertEqual(table.COLUMNS, 18)
        self.assertEqual(table.ROWS, 10)

    def test_every_element_is_placed_once_at_its_data_position(self):
        self.assertEqual(len(self.element_cells), 118)
        self.assertEqual(len({cell['number'] for cell in self.element_cells}), 118)
        for cell in self.element_cells:
            element = self.by_number[cell['number']]
            self.assertEqual(cell['symbol'], element['symbol'])
            self.assertEqual(cell['name'], element['name'])
            self.assertEqual(cell['name_ru'], element['name_ru'])
            self.assertEqual(cell['mass'], element['atomic_mass'])
            self.assertEqual(cell['category'], element['category'])
            self.assertEqual((cell['column'], cell['row']), (element['xpos'], element['ypos']))
            self.assertEqual(self.grid[cell['row'] - 1][cell['column'] - 1], cell)

    def test_cells_are_in_reading_order(self):
        self.assertEqual(self.element_cells[0]['symbol'], 'H')
        self.assertEqual(self.element_cells[1]['symbol'], 'He')
        self.assertEqual(self.element_cells[2]['symbol'], 'Li')
        self.assertEqual(self.element_cells[-1]['symbol'], 'Lr')
        self.assertIn('Og', {cell['symbol'] for cell in self.element_cells})

    def test_f_block_placeholders(self):
        lanthanides = self.grid[5][2]
        self.assertEqual(lanthanides['kind'], 'placeholder')
        self.assertEqual(lanthanides['label'], '57-71')
        self.assertEqual(lanthanides['category'], 'lanthanide')
        self.assertEqual(lanthanides['color'], table.CATEGORY_COLORS['lanthanide'])

        actinides = self.grid[6][2]
        self.assertEqual(actinides['kind'], 'placeholder')
        self.assertEqual(actinides['label'], '89-103')
        self.assertEqual(actinides['category'], 'actinide')
        self.assertEqual(actinides['color'], table.CATEGORY_COLORS['actinide'])

    def test_f_block_rows_hold_the_lanthanides_and_actinides(self):
        row_nine = [cell['symbol'] for cell in self.grid[8] if cell is not None]
        row_ten = [cell['symbol'] for cell in self.grid[9] if cell is not None]
        self.assertEqual(len(row_nine), 15)
        self.assertEqual(len(row_ten), 15)
        self.assertEqual((row_nine[0], row_nine[-1]), ('La', 'Lu'))
        self.assertEqual((row_ten[0], row_ten[-1]), ('Ac', 'Lr'))
        self.assertEqual([cell['symbol'] for cell in self.grid[8][2:17]], row_nine)
        self.assertEqual(
            [cell['symbol'] for cell in self.grid[9][2:17]],
            row_ten,
        )

    def test_row_eight_is_the_separator_and_every_empty_cell_is_empty(self):
        self.assertTrue(all(cell is None for cell in self.grid[7]))
        self.assertEqual(sum(cell is None for row in self.grid for cell in row), 60)
        occupied = {
            (cell['column'], cell['row'])
            for row in self.grid for cell in row if cell is not None
        }
        for cell in self.element_cells:
            self.assertIn((cell['column'], cell['row']), occupied)

    def test_categories_have_distinct_hex_colors(self):
        self.assertEqual(set(table.CATEGORY_COLORS), element_table.CATEGORIES)
        self.assertEqual(len(set(table.CATEGORY_COLORS.values())), 10)
        for value in table.CATEGORY_COLORS.values():
            self.assertRegex(value, table.HEX_COLOR_RE)

    def test_summary_matches_the_grid(self):
        self.assertEqual(
            table.summary(self.document),
            {'columns': 18, 'rows': 10, 'elements': 118, 'placeholders': 2},
        )
        self.assertEqual(len(table.cells(self.document)), 120)

    def test_collision_is_rejected(self):
        broken = copy.deepcopy(self.document)
        broken['elements'][1]['xpos'] = broken['elements'][0]['xpos']
        broken['elements'][1]['ypos'] = broken['elements'][0]['ypos']
        with self.assertRaises(table.TableLayoutError):
            table.layout(broken)

    def test_out_of_grid_position_is_rejected(self):
        broken = copy.deepcopy(self.document)
        broken['elements'][0]['xpos'] = 19
        with self.assertRaises(table.TableLayoutError):
            table.layout(broken)

    def test_separator_row_is_reserved(self):
        broken = copy.deepcopy(self.document)
        broken['elements'][0]['ypos'] = table.SEPARATOR_ROW
        with self.assertRaises(table.TableLayoutError):
            table.layout(broken)

    def test_unknown_category_is_rejected(self):
        broken = copy.deepcopy(self.document)
        broken['elements'][0]['category'] = 'plasma'
        with self.assertRaises(table.TableLayoutError):
            table.layout(broken)


if __name__ == '__main__':
    unittest.main()
