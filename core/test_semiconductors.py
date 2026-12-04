import math
import unittest

import semiconductors as s


class SemiconductorModelTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.materials = s.load()
        cls.si = next(m for m in cls.materials if m['id'] == 'si')
        cls.ge = next(m for m in cls.materials if m['id'] == 'ge')

    def test_materials_load_and_validate(self):
        self.assertEqual([m['id'] for m in self.materials], ['si', 'ge', 'gaas'])
        self.assertEqual(s.validate(self.materials), [])
        for material in self.materials:
            self.assertIn('name_ru', material)
            self.assertGreater(material['eg_ev'], 0)

    def test_validation_rejects_missing_and_duplicate(self):
        broken = [dict(self.si)]
        del broken[0]['eps_r']
        self.assertTrue(any('eps_r' in e for e in s.validate(broken)))
        duplicate = [self.si, dict(self.si)]
        self.assertTrue(any('duplicate' in e for e in s.validate(duplicate)))
        self.assertTrue(s.validate([]))

    def test_intrinsic_density_grows_with_temperature(self):
        cold = s.intrinsic_density(self.si, 250)
        warm = s.intrinsic_density(self.si, 300)
        hot = s.intrinsic_density(self.si, 400)
        self.assertLess(cold, warm)
        self.assertLess(warm, hot)
        self.assertAlmostEqual(warm, 1e10, delta=1e5)
        # Eg/(2k) ~ 6500 K, so 100 K is a large jump.
        self.assertGreater(hot / warm, 100)

    def test_built_in_potential_matches_textbook(self):
        v_bi = s.built_in_potential(self.si, 1e16, 1e16)
        self.assertAlmostEqual(v_bi, 0.714, delta=0.01)
        # Ge has a smaller gap and a much larger n_i.
        self.assertLess(s.built_in_potential(self.ge, 1e16, 1e16), v_bi)

    def test_depletion_width_and_capacitance(self):
        width = s.depletion_width(self.si, 1e16, 1e16)
        self.assertAlmostEqual(width * 1e6, 0.430, delta=0.01)
        cap = s.junction_capacitance(self.si, 1e16, 1e16)
        self.assertAlmostEqual(cap * 1e5, 24.1, delta=0.5)
        # C/A = eps / W, so capacitance falls as the zone widens.
        self.assertLess(s.junction_capacitance(self.si, 1e16, 1e16, -2),
                        s.junction_capacitance(self.si, 1e16, 1e16, 0))

    def test_forward_bias_narrows_reverse_widens(self):
        zero = s.depletion_width(self.si, 1e16, 1e16, 0)
        forward = s.depletion_width(self.si, 1e16, 1e16, 0.4)
        reverse = s.depletion_width(self.si, 1e16, 1e16, -2)
        self.assertLess(forward, zero)
        self.assertGreater(reverse, zero)
        self.assertAlmostEqual(forward / zero, math.sqrt((0.714 - 0.4) / 0.714), delta=0.02)

    def test_depletion_extends_into_the_lighter_doped_side(self):
        # W_p / W_n = N_D / N_A, so the lightly doped side carries the zone.
        p_side, n_side = s.depletion_sides(self.si, 1e17, 1e15, 0)
        self.assertLess(p_side, n_side)
        self.assertAlmostEqual(p_side / n_side, 1e-2, delta=1e-4)
        self.assertAlmostEqual(p_side + n_side, s.depletion_width(self.si, 1e17, 1e15, 0))

    def test_peak_field(self):
        field = s.max_field(self.si, 1e16, 1e16, 0)
        self.assertAlmostEqual(field / 1e6, 3.32, delta=0.1)
        self.assertGreater(s.max_field(self.si, 1e16, 1e16, -1), field)

    def test_shockley(self):
        self.assertAlmostEqual(s.shockley(0.0), 0.0, places=9)
        self.assertAlmostEqual(s.shockley(-1.0), -1.0, delta=1e-6)
        self.assertGreater(s.shockley(0.3), 1e4)
        self.assertLess(s.shockley(0.3, ideality=2), s.shockley(0.3, ideality=1))
        with self.assertRaises(s.SemiconductorError):
            s.shockley(0.1, ideality=0)

    def test_saturation_current_scales_as_ni_squared(self):
        self.assertAlmostEqual(s.saturation_scale(self.si, 1e16, 1e16), 1.0, delta=1e-12)
        hot = s.saturation_scale(self.si, 1e16, 1e16, 350)
        self.assertGreater(hot, 100)

    def test_report_is_json_ready(self):
        row = s.report(self.si)
        for key in ('v_bi', 'width_um', 'cap_nf_cm2', 'field_mv_m', 'i_rel', 'ni_cm3'):
            self.assertIn(key, row)
        self.assertAlmostEqual(row['width_um'], 0.430, delta=0.01)
        self.assertEqual(row['i_rel'], 0.0)

    def test_bad_input(self):
        with self.assertRaises(s.SemiconductorError):
            s.built_in_potential(self.si, 0, 1e16)
        with self.assertRaises(s.SemiconductorError):
            s.intrinsic_density(self.si, 0)


if __name__ == '__main__':
    unittest.main()
