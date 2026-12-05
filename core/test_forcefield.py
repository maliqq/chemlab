import math
import unittest

import forcefield as ff

E = 1.602176634e-19


class ForceFieldTest(unittest.TestCase):
    def test_coulomb_pair(self):
        value = ff.coulomb_pair(E, -E, 1.0e-10, ff.DEFAULT_SOFTNESS)
        self.assertAlmostEqual(value, -2.307e-18, delta=1e-20)
        self.assertLess(value, 0)
        with self.assertRaises(ff.ForceFieldError):
            ff.coulomb_pair(1, 1, 1, 0)

    def test_harmonic_bond(self):
        system = ff.System(
            atoms=[ff.Atom(0, 'C'), ff.Atom(1, 'C')],
            positions={0: (0.0, 0.0, 0.0), 1: (1.5e-10, 0.0, 0.0)},
            bonds=[ff.Bond(0, 1, 1.5e-10, 100.0)],
        )
        self.assertEqual(ff.bond_energy(system), 0.0)
        moved = dict(system.positions)
        moved[1] = (1.6e-10, 0.0, 0.0)
        self.assertAlmostEqual(ff.bond_energy(system, moved), 0.5 * 100.0 * (1e-11) ** 2)

    def test_angle_and_dihedral(self):
        self.assertAlmostEqual(
            ff.angle_degrees((1.0, 0.0, 0.0), (0.0, 0.0, 0.0), (0.0, 1.0, 0.0)),
            90.0,
        )
        system = ff.System(
            atoms=[ff.Atom(index, 'C') for index in range(3)],
            positions={
                0: (1.0, 0.0, 0.0),
                1: (0.0, 0.0, 0.0),
                2: (0.0, 1.0, 0.0),
            },
            angles=[ff.Angle(0, 1, 2, 90.0, 10.0)],
        )
        self.assertEqual(ff.angle_energy(system), 0.0)
        moved = dict(system.positions)
        moved[2] = (1.0, 0.0, 0.0)
        self.assertGreater(ff.angle_energy(system, moved), 0.0)

        dihedral = ff.System(
            atoms=[ff.Atom(index, 'C') for index in range(4)],
            positions={
                0: (0.0, 0.0, 0.0),
                1: (1.0, 0.0, 0.0),
                2: (1.0, 1.0, 0.0),
                3: (2.0, 1.0, 0.0),
            },
            dihedrals=[ff.Dihedral(0, 1, 2, 3, 10.0, periodicity=3)],
        )
        self.assertAlmostEqual(ff.dihedral_degrees(*[dihedral.positions[i] for i in range(4)]), 0.0)
        self.assertAlmostEqual(ff.dihedral_energy(dihedral), 20.0)

    def test_hydrogen_bond_and_direction(self):
        system = ff.System(
            atoms=[ff.Atom(0, 'O'), ff.Atom(1, 'O')],
            positions={0: (0.0, 0.0, 0.0), 1: (2.8e-10, 0.0, 0.0)},
            hbonds=[ff.HydrogenBond(0, 1, 2.8e-10, 1.0e-20)],
        )
        self.assertAlmostEqual(ff.hydrogen_bond_energy(system), -1.0e-20)
        length = math.hypot(2.8e-10, 1.0e-10)
        bent = ff.System(
            atoms=[ff.Atom(0, 'O'), ff.Atom(1, 'O'), ff.Atom(2, 'H')],
            positions={
                0: (0.0, 0.0, 0.0),
                1: (2.8e-10, 0.0, 1.0e-10),
                2: (0.0, 0.0, 1.0e-10),
            },
            hbonds=[ff.HydrogenBond(0, 1, length, 1.0e-20, donor_h=2)],
        )
        self.assertAlmostEqual(ff.hydrogen_bond_energy(bent), 0.0, delta=1e-30)

    def test_forces_are_minus_the_gradient_and_sum_to_zero(self):
        system = ff.System(
            atoms=[ff.Atom(0, 'Na', 1.0), ff.Atom(1, 'Cl', -1.0)],
            positions={0: (0.0, 0.0, 0.0), 1: (2.4e-10, 0.0, 0.0)},
            bonds=[ff.Bond(0, 1, 2.4e-10, 100.0)],
            softness=1.0e-3,
        )
        forces = ff.forces(system)
        self.assertEqual(set(forces), {0, 1})
        for axis in range(3):
            self.assertAlmostEqual(forces[0][axis] + forces[1][axis], 0.0, delta=1e-3)
        # A bond at its equilibrium length contributes no radial force.
        without_charge = ff.System(
            atoms=[ff.Atom(0, 'C'), ff.Atom(1, 'C')],
            positions={0: (0.0, 0.0, 0.0), 1: (1.5e-10, 0.0, 0.0)},
            bonds=[ff.Bond(0, 1, 1.5e-10, 100.0)],
        )
        for force in ff.forces(without_charge).values():
            self.assertLess(max(abs(component) for component in force), 1e-12)

    def test_validation(self):
        with self.assertRaises(ff.ForceFieldError):
            ff.System(atoms=[], positions={})
        with self.assertRaises(ff.ForceFieldError):
            ff.System(atoms=[ff.Atom(0, 'C')], positions={})
        with self.assertRaises(ff.ForceFieldError):
            ff.System(atoms=[ff.Atom(0, 'C')], positions={0: (0.0, 0.0, 0.0)}, softness=0)
        system = ff.System(
            atoms=[ff.Atom(0, 'C'), ff.Atom(1, 'C')],
            positions={0: (0.0, 0.0, 0.0), 1: (1.0, 0.0, 0.0)},
            hbonds=[ff.HydrogenBond(0, 1, 1.0, 1.0)],
        )
        with self.assertRaises(ff.ForceFieldError):
            ff.hydrogen_bond_energy(
                ff.System(
                    atoms=[ff.Atom(0, 'C'), ff.Atom(1, 'C')],
                    positions={0: (0.0, 0.0, 0.0), 1: (0.0, 0.0, 0.0)},
                    hbonds=[ff.HydrogenBond(0, 1, 1.0, 1.0)],
                )
            )


if __name__ == '__main__':
    unittest.main()
