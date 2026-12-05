"""Partial and formal charges for the molecular graph.

This is the first module of the simulation layer: it turns the graph's formal
charges into effective ``q_i`` values that the Coulomb force field can use.
The model is a deterministic electronegativity equalisation without explicit
Coulomb screening:

* every atom is represented by its Pauling electronegativity ``chi`` and
  Parr-Pearson hardness ``eta`` (eV);
* the effective hardness grows with coordination, a simple shielding term;
* the polarisation ``delta_i = (lambda - chi_i) / eta_i`` is shifted by
  ``lambda`` so that ``sum(delta_i) = 0``; formal charges are kept as the base.

Implicit hydrogens are treated as virtual atoms bonded to their parent and are
reported separately: ``charge_report['hydrogens']`` holds one charge per
implicit H. This keeps the real-atom list identical to ``molecule.py`` while
still allowing water, methane and benzene to polarise correctly.

Metals and elements without a calibrated pair of parameters fall back to pure
formal charges and set ``supported = False``.

    python3 core/charges.py --id water
"""

from __future__ import annotations

import argparse
import math
from dataclasses import dataclass
from pathlib import Path

try:
    from . import molecules
    from .molecule import Molecule, parse
except ImportError:
    import molecules
    from molecule import Molecule, parse


class ChargeError(ValueError):
    """The molecule cannot be charged by this model."""


# Pauling electronegativity, eV. Values for the elements that dominate the
# small-molecule library; anything else falls back to formal charges.
ELECTRONEGATIVITY = {
    'H': 2.20, 'B': 2.04, 'C': 2.55, 'N': 3.04, 'O': 3.44, 'F': 3.98,
    'Si': 1.90, 'P': 2.19, 'S': 2.58, 'Cl': 3.16, 'Se': 2.55, 'Br': 2.96,
    'I': 2.66, 'As': 2.18,
}

# Parr-Pearson absolute hardness, eV. The ratio chi/eta controls how much a
# site polarises; these are teaching values, not a replacement for Gasteiger.
HARDNESS = {
    'H': 6.40, 'B': 4.60, 'C': 5.00, 'N': 7.30, 'O': 6.10, 'F': 7.00,
    'Si': 3.80, 'P': 4.90, 'S': 4.10, 'Cl': 4.70, 'Se': 4.10, 'Br': 4.20,
    'I': 3.70, 'As': 4.30,
}

MODEL = 'electronegativity-equalisation/1'
SHIELDING = 0.25


@dataclass
class Site:
    """One chargeable site: a real atom or a virtual implicit hydrogen."""

    index: int
    element: str
    formal: int
    parent: int | None = None
    degree: int = 1


def formal_charges(molecule: Molecule) -> list[int]:
    if not molecule.atoms:
        raise ChargeError('molecule has no atoms')
    return [atom.charge for atom in molecule.atoms]


def _sites(molecule: Molecule) -> list[Site]:
    sites = [
        Site(index=atom.id, element=atom.element, formal=atom.charge)
        for atom in molecule.atoms
    ]
    for atom in molecule.atoms:
        for _ in range(max(0, atom.hydrogens)):
            sites.append(
                Site(index=atom.id, element='H', formal=0, parent=atom.id)
            )
    return sites


def _degrees(molecule: Molecule) -> dict[int, int]:
    degree = {atom.id: 0 for atom in molecule.atoms}
    for bond in molecule.bonds:
        degree[bond.a] = degree.get(bond.a, 0) + 1
        degree[bond.b] = degree.get(bond.b, 0) + 1
    for atom in molecule.atoms:
        degree[atom.id] += max(0, atom.hydrogens)
    return degree


def _effective_hardness(element: str, degree: int) -> float:
    hardness = HARDNESS[element]
    return hardness * (1 + SHIELDING * max(0, degree - 1))


def _supported(molecule: Molecule) -> bool:
    return all(
        atom.element in ELECTRONEGATIVITY and atom.element in HARDNESS
        for atom in molecule.atoms
    )


def charge_report(molecule: Molecule) -> dict:
    """Return formal and partial charges for the molecule.

    ``atoms[i]['partial']`` is the effective charge on the real atom;
    ``hydrogens`` lists the virtual implicit-H charge for each parent atom.
    """
    if not molecule.atoms:
        raise ChargeError('molecule has no atoms')
    formal = formal_charges(molecule)
    supported = _supported(molecule)
    if not supported:
        return {
            'model': MODEL,
            'supported': False,
            'net_charge': sum(formal),
            'atoms': [
                {
                    'id': atom.id,
                    'element': atom.element,
                    'formal': atom.charge,
                    'partial': float(atom.charge),
                    'hydrogens': max(0, atom.hydrogens),
                }
                for atom in molecule.atoms
            ],
            'hydrogens': [
                {'parent': atom.id, 'count': max(0, atom.hydrogens), 'charge': 0.0}
                for atom in molecule.atoms
                if atom.hydrogens
            ],
        }

    degrees = _degrees(molecule)
    sites = _sites(molecule)
    weights = []
    for site in sites:
        degree = degrees.get(site.index, 1) if site.parent is None else 1
        eta = _effective_hardness(site.element, degree)
        weights.append((ELECTRONEGATIVITY[site.element], eta))

    # sum (lambda - chi_i) / eta_i = 0  =>  lambda = sum(chi_i/eta_i)/sum(1/eta_i)
    numerator = sum(chi / eta for chi, eta in weights)
    denominator = sum(1 / eta for _, eta in weights)
    lam = numerator / denominator

    partial: dict[int, float] = {atom.id: float(atom.charge) for atom in molecule.atoms}
    hydrogen_charge: dict[int, float] = {}
    for site, (chi, eta) in zip(sites, weights):
        delta = (lam - chi) / eta
        if site.parent is None:
            partial[site.index] += delta
        else:
            hydrogen_charge[site.index] = hydrogen_charge.get(site.index, 0.0) + delta

    return {
        'model': MODEL,
        'supported': True,
        'net_charge': sum(partial.values()) + sum(hydrogen_charge.values()),
        'atoms': [
            {
                'id': atom.id,
                'element': atom.element,
                'formal': atom.charge,
                'partial': partial[atom.id],
                'hydrogens': max(0, atom.hydrogens),
            }
            for atom in molecule.atoms
        ],
        'hydrogens': [
            {
                'parent': atom.id,
                'count': max(0, atom.hydrogens),
                'charge': hydrogen_charge.get(atom.id, 0.0) / max(1, atom.hydrogens),
            }
            for atom in molecule.atoms
            if atom.hydrogens
        ],
    }


def partial_charges(molecule: Molecule) -> list[float]:
    """Effective charge on each real atom, in the molecule's atom order."""
    return [site['partial'] for site in charge_report(molecule)['atoms']]


def charge_of(molecule: Molecule, atom_id: int) -> float:
    for site in charge_report(molecule)['atoms']:
        if site['id'] == atom_id:
            return site['partial']
    raise ChargeError(f'atom {atom_id} is not in the molecule')


def _library():
    entries = {entry['id']: entry for entry in molecules.load_all()}
    return entries


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--id', default=None, help='molecule id, e.g. water')
    parser.add_argument('--json', action='store_true')
    args = parser.parse_args()
    entries = _library()
    if args.id is not None:
        if args.id not in entries:
            raise SystemExit(f'unknown molecule: {args.id}')
        selected = [entries[args.id]]
    else:
        selected = [
            entries[key]
            for key in ('water', 'methane', 'ammonia', 'benzene')
            if key in entries
        ]
    for entry in selected:
        report = charge_report(parse(entry['syntax']))
        if args.json:
            import json
            print(json.dumps({'id': entry['id'], **report}, ensure_ascii=False))
            continue
        print(f"{entry['id']} ({entry['name']}): net {report['net_charge']:+.3f}, "
              f"supported={report['supported']}")
        for site in report['atoms']:
            print(
                f"  {site['id']:>2} {site['element']:<3} "
                f"formal {site['formal']:+d}  partial {site['partial']:+.4f}"
            )
        for hydrogen in report['hydrogens']:
            print(
                f"  H on {hydrogen['parent']:>2}: "
                f"{hydrogen['count']} x {hydrogen['charge']:+.4f}"
            )


if __name__ == '__main__':
    main()
