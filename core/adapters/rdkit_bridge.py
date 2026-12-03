"""RDKit bridge for molecules: 3D coordinates, charges, rings and ADME.

The bridge reads the canonical ``primary`` block only. It never changes the
source DSL or the stdlib parser. RDKit is optional and imported lazily, so
``import core.adapters.rdkit_bridge`` works on a plain Python install.

    python3 core/adapters/rdkit_bridge.py --ir core/ir-dist/all.json
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from collections import Counter
from pathlib import Path

# Running this file directly puts ``core/adapters`` on sys.path; ``ir`` lives
# one level up. Keep the import working both as a package and as a CLI.
CORE_ROOT = Path(__file__).resolve().parents[1]
if str(CORE_ROOT) not in sys.path:
    sys.path.insert(0, str(CORE_ROOT))

try:
    from .. import ir
except ImportError:  # running with ``cd core``
    import ir

try:
    from . import AdapterUnavailable
except ImportError:
    class AdapterUnavailable(RuntimeError):
        """The optional scientific library behind an adapter is not installed."""


NAME = 'rdkit'
DOMAIN = 'molecule'
MASS_TOLERANCE = 0.05


class BridgeError(ValueError):
    """The primary molecule cannot be represented by RDKit."""


def _load():
    try:
        from rdkit import Chem, __version__
        from rdkit.Chem import AllChem, Descriptors, Lipinski, rdMolDescriptors
    except ImportError as error:
        raise AdapterUnavailable(
            "RDKit is not installed; install the optional sci extra, e.g. "
            "python3 -m pip install rdkit"
        ) from error
    return Chem, AllChem, Descriptors, Lipinski, rdMolDescriptors, __version__


def available() -> bool:
    try:
        _load()
    except AdapterUnavailable:
        return False
    return True


_BOND_TYPES = {
    1.0: 'SINGLE',
    1.5: 'AROMATIC',
    2.0: 'DOUBLE',
    3.0: 'TRIPLE',
}


def _construct(primary: dict):
    Chem, _, _, _, _, _ = _load()
    atoms = primary.get('atoms')
    bonds = primary.get('bonds')
    if not isinstance(atoms, list) or not atoms:
        raise BridgeError('molecule has no atoms')
    if not isinstance(bonds, list):
        raise BridgeError('molecule bonds are not a list')

    molecule = Chem.RWMol()
    for atom in atoms:
        symbol = str(atom.get('element') or '')
        try:
            rd_atom = Chem.Atom(symbol)
        except Exception as error:
            raise BridgeError(f'unknown element {symbol!r}') from error
        rd_atom.SetFormalCharge(int(atom.get('charge_formal') or 0))
        molecule.AddAtom(rd_atom)

    for index, bond in enumerate(bonds):
        order = float(bond.get('order'))
        name = _BOND_TYPES.get(order)
        if name is None:
            raise BridgeError(f'bond {index} has unsupported order {order}')
        bond_type = getattr(Chem.BondType, name)
        a, b = int(bond['a']), int(bond['b'])
        try:
            molecule.AddBond(a, b, bond_type)
        except Exception as error:
            raise BridgeError(f'bond {index} references an invalid atom') from error
        if bond_type == Chem.BondType.AROMATIC:
            molecule.GetAtomWithIdx(a).SetIsAromatic(True)
            molecule.GetAtomWithIdx(b).SetIsAromatic(True)

    _normalise(molecule, Chem)
    try:
        Chem.SanitizeMol(molecule)
    except Exception as error:
        raise BridgeError(str(error)) from error
    return molecule.GetMol()


def _normalise(molecule, Chem) -> None:
    """Repair resonance and ionic sketches that the compact DSL cannot encode.

    Two cases matter for the current 101-molecule library:

    * an explicit H bridging N and a halogen (``NH4Cl`` sketch) is really an
      ionic pair, so the H-halogen bond is removed and the halogen gets ``-1``;
    * ozone and nitrate are drawn with one double bond too many, so a double
      bond is reduced and the neighbouring terminal atom gets ``-1``.
    """
    table = Chem.GetPeriodicTable()

    for atom in list(molecule.GetAtoms()):
        if atom.GetSymbol() != 'H' or atom.GetDegree() != 2:
            continue
        for bond in list(atom.GetBonds()):
            other = bond.GetOtherAtom(atom)
            if other.GetSymbol() in {'F', 'Cl', 'Br', 'I'}:
                molecule.RemoveBond(atom.GetIdx(), other.GetIdx())
                other.SetFormalCharge(-1)
                break

    for atom in molecule.GetAtoms():
        valence = sum(bond.GetBondTypeAsDouble() for bond in atom.GetBonds())
        valences = list(table.GetValenceList(atom.GetAtomicNum()))
        maximum = max(valences) if valences else 0
        if not maximum or valence <= maximum:
            continue
        if atom.GetSymbol() not in {'N', 'P', 'O', 'S'}:
            continue
        atom.SetFormalCharge(1)
        target = maximum + 1
        while valence > target:
            reduced = False
            for bond in atom.GetBonds():
                if bond.GetBondType() == Chem.BondType.DOUBLE:
                    bond.SetBondType(Chem.BondType.SINGLE)
                    bond.GetOtherAtom(atom).SetFormalCharge(-1)
                    valence -= 1
                    reduced = True
                    break
            if not reduced:
                break


def _atom_counts(molecule, Chem) -> dict[str, int]:
    with_hydrogens = Chem.AddHs(molecule)
    counts = Counter(atom.GetSymbol() for atom in with_hydrogens.GetAtoms())
    return dict(sorted(counts.items()))


def _heavy_atoms(molecule) -> int:
    return sum(1 for atom in molecule.GetAtoms() if atom.GetAtomicNum() > 1)


def _heavy_bonds(molecule) -> int:
    return sum(
        1
        for bond in molecule.GetBonds()
        if bond.GetBeginAtom().GetAtomicNum() > 1
        and bond.GetEndAtom().GetAtomicNum() > 1
    )


def _coordinates(molecule, Chem, AllChem):
    with_hydrogens = Chem.AddHs(molecule)
    params = AllChem.ETKDGv3()
    params.randomSeed = 0xC0FFEE
    status = AllChem.EmbedMolecule(with_hydrogens, params)
    if status != 0:
        status = AllChem.EmbedMolecule(
            with_hydrogens, randomSeed=0xC0FFEE, useRandomCoords=True
        )
    if status != 0:
        return None, None
    if AllChem.MMFFHasAllMoleculeParams(with_hydrogens):
        try:
            AllChem.MMFFOptimizeMolecule(with_hydrogens)
        except Exception:
            pass
    positions = with_hydrogens.GetConformer().GetPositions()
    primary_count = molecule.GetNumAtoms()
    coordinates = [
        [round(float(value), 6) for value in positions[index]]
        for index in range(primary_count)
    ]
    hydrogens = [
        [round(float(value), 6) for value in positions[index]]
        for index in range(primary_count, len(positions))
    ]
    return coordinates, hydrogens


def _gasteiger(molecule, AllChem) -> list[float]:
    try:
        AllChem.ComputeGasteigerCharges(molecule)
    except Exception:
        return []
    charges = []
    for atom in molecule.GetAtoms():
        value = atom.GetProp('_GasteigerCharge') if atom.HasProp('_GasteigerCharge') else '0'
        try:
            number = float(value)
        except ValueError:
            number = 0.0
        charges.append(round(number, 6) if math.isfinite(number) else 0.0)
    return charges


def _adme(molecule, Descriptors, Lipinski, rdMolDescriptors) -> dict:
    mass = float(Descriptors.MolWt(molecule))
    logp = float(Descriptors.MolLogP(molecule))
    donors = int(Lipinski.NumHDonors(molecule))
    acceptors = int(Lipinski.NumHAcceptors(molecule))
    tpsa = float(rdMolDescriptors.CalcTPSA(molecule))
    rotatable = int(rdMolDescriptors.CalcNumRotatableBonds(molecule))
    return {
        'mw': round(mass, 3),
        'clogp': round(logp, 3),
        'hbd': donors,
        'hba': acceptors,
        'tpsa': round(tpsa, 3),
        'rotatable_bonds': rotatable,
        'lipinski_pass': (
            mass <= 500 and logp <= 5 and donors <= 5 and acceptors <= 10
        ),
    }


def _expected_counts(primary: dict) -> dict[str, int]:
    counts: Counter[str] = Counter()
    for atom in primary.get('atoms', []):
        element = str(atom.get('element'))
        counts[element] += 1
        hydrogens = int(atom.get('hydrogens') or 0)
        if hydrogens:
            counts['H'] += hydrogens
    return dict(sorted(counts.items()))


def enrich(document: dict, with_3d: bool = True) -> dict:
    """Return the ``enriched`` block for one molecule document."""
    if document.get('domain') != DOMAIN:
        raise BridgeError(f'expected a {DOMAIN} document')
    primary = document.get('primary')
    if not isinstance(primary, dict):
        raise BridgeError('document has no primary block')
    Chem, AllChem, Descriptors, Lipinski, rdMolDescriptors, version = _load()
    molecule = _construct(primary)
    counts = _atom_counts(molecule, Chem)
    heavy_count = _heavy_atoms(molecule)
    heavy_bonds = _heavy_bonds(molecule)
    heavy_coords, hydrogen_coords = (
        _coordinates(molecule, Chem, AllChem) if with_3d else (None, None)
    )
    try:
        canonical_smiles = Chem.MolToSmiles(molecule, canonical=True)
    except Exception:
        canonical_smiles = None
    try:
        inchikey = Chem.MolToInchiKey(molecule)
    except Exception:
        inchikey = None
    return {
        'adapter': f'rdkit@{version}',
        'formula': rdMolDescriptors.CalcMolFormula(molecule),
        'mass_g_mol': round(float(Descriptors.MolWt(molecule)), 6),
        'atom_counts': counts,
        'heavy_atom_count': heavy_count,
        'heavy_bond_count': heavy_bonds,
        'net_charge': sum(atom.GetFormalCharge() for atom in molecule.GetAtoms()),
        'canonical_smiles': canonical_smiles,
        'inchikey': inchikey,
        'sssr': [sorted(int(index) for index in ring) for ring in Chem.GetSymmSSSR(molecule)],
        'gasteiger_charges': _gasteiger(molecule, AllChem),
        'coords_3d': heavy_coords,
        'hydrogen_coords_3d': hydrogen_coords,
        'adme': _adme(molecule, Descriptors, Lipinski, rdMolDescriptors),
    }


def verify(primary: dict, enriched: dict) -> list[str]:
    """Compare the enriched block with the deterministic primary graph."""
    errors = []
    expected = _expected_counts(primary)
    actual = enriched.get('atom_counts')
    if actual != expected:
        errors.append(f'atom counts differ: primary {expected}, enriched {actual}')
    mass = enriched.get('mass_g_mol')
    if not isinstance(mass, (int, float)):
        errors.append('enriched mass_g_mol is missing')
    elif abs(float(mass) - float(primary.get('mass_g_mol', 0))) > MASS_TOLERANCE:
        errors.append(
            f"mass differs: primary {primary.get('mass_g_mol')}, enriched {mass}"
        )
    heavy = sum(1 for atom in primary.get('atoms', []) if atom.get('element') != 'H')
    if enriched.get('heavy_atom_count') != heavy:
        errors.append(
            f"heavy atom count differs: primary {heavy}, enriched {enriched.get('heavy_atom_count')}"
        )
    elements = {
        atom.get('id'): atom.get('element') for atom in primary.get('atoms', [])
    }
    bonds = sum(
        1
        for bond in primary.get('bonds', [])
        if elements.get(bond.get('a')) != 'H' and elements.get(bond.get('b')) != 'H'
    )
    if enriched.get('heavy_bond_count') != bonds:
        errors.append(
            f"heavy bond count differs: primary {bonds}, enriched {enriched.get('heavy_bond_count')}"
        )
    if enriched.get('net_charge') != int(primary.get('net_charge', 0)):
        errors.append(
            f"net charge differs: primary {primary.get('net_charge')}, enriched {enriched.get('net_charge')}"
        )
    coords = enriched.get('coords_3d')
    if coords is not None:
        atom_count = len(primary.get('atoms', []))
        if not isinstance(coords, list) or len(coords) != atom_count:
            errors.append('coords_3d length does not match the atom count')
        elif any(
            not isinstance(point, list)
            or len(point) != 3
            or any(not math.isfinite(float(value)) for value in point)
            for point in coords
        ):
            errors.append('coords_3d contains a non-finite coordinate')
    return errors


def check_ir(document: dict) -> list[str]:
    """Non-invasive structural check; does not modify the document."""
    errors = []
    if document.get('domain') != DOMAIN:
        return [f'RDKit bridge only handles {DOMAIN} documents']
    primary = document.get('primary')
    if not isinstance(primary, dict):
        return ['document has no primary block']
    try:
        _construct(primary)
    except Exception as error:
        errors.append(str(error))
        return errors
    enriched = document.get('enriched') or {}
    if enriched:
        errors.extend(verify(primary, enriched))
    return errors


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--ir', type=Path, default=Path('core/ir-dist/all.json'))
    parser.add_argument('--json', action='store_true')
    args = parser.parse_args()
    payload = json.loads(args.ir.read_text(encoding='utf-8'))
    documents = [
        document
        for document in payload.get('documents', [])
        if document.get('domain') == DOMAIN
    ]
    failures = []
    for document in documents:
        try:
            enriched = enrich(document, with_3d=False)
        except BridgeError as error:
            failures.append((document['id'], str(error)))
            continue
        errors = verify(document['primary'], enriched)
        if errors:
            failures.append((document['id'], '; '.join(errors)))
    if args.json:
        print(json.dumps(
            {'checked': len(documents), 'failures': failures},
            ensure_ascii=False,
            indent=2,
        ))
    else:
        print(f'{len(documents)} molecules, {len(failures)} failures')
        for identifier, error in failures:
            print(f'  {identifier}: {error}')
    if failures:
        raise SystemExit(1)


if __name__ == '__main__':
    main()
