"""A small molecular-graph syntax for chemlab.

The notation is deliberately closer to a readable graph than to SMILES:

    c - c - n - [^oh] - p - [_oh]
    (0) - c
    c{1} - c - c - c - c - c{1}

Rules:

* lower-case element symbols: ``c``, ``n``, ``o``, ``p``, ``s``, ``cl`` ...
* ``-`` single, ``=`` double, ``#`` triple, ``:`` aromatic, ``.`` disconnect
* hydrogens are implicit and never written
* ``[ ... ]`` is a chain fragment (a group); it continues the chain
* ``( ... )`` is a branch; the main chain continues after it
* ``[^oh]`` / ``[_oh]`` put the group up/down (stereo marker on the first atom)
* ``(0)`` is the benzene ring template; ``(1)`` pyridine, ``(2)`` cyclohexane
* ``{n}`` opens/closes an explicit ring labelled ``n``

The parser returns a plain graph: atoms with element, aromatic flag, stereo and
implicit hydrogens, plus bonds with order. It is intentionally independent of
the renderer and of the planned Rust/WASM simulation kernel.
"""

from __future__ import annotations

import argparse
import json
import re
from dataclasses import dataclass, field
from pathlib import Path

try:
    from . import composition
    from . import templates as template_registry
    from .rings import analyze as analyze_rings
except ImportError:
    import composition
    import templates as template_registry
    from rings import analyze as analyze_rings

ELEMENTS = {
    'h', 'he', 'li', 'be', 'b', 'c', 'n', 'o', 'f', 'ne', 'na', 'mg', 'al',
    'si', 'p', 's', 'cl', 'ar', 'k', 'ca', 'sc', 'ti', 'v', 'cr', 'mn', 'fe',
    'co', 'ni', 'cu', 'zn', 'ga', 'ge', 'as', 'se', 'br', 'kr', 'rb', 'sr',
    'y', 'zr', 'nb', 'mo', 'tc', 'ru', 'rh', 'pd', 'ag', 'cd', 'in', 'sn',
    'sb', 'te', 'i', 'xe', 'cs', 'ba', 'la', 'ce', 'pr', 'nd', 'pm', 'sm',
    'eu', 'gd', 'tb', 'dy', 'ho', 'er', 'tm', 'yb', 'lu', 'hf', 'ta', 'w',
    're', 'os', 'ir', 'pt', 'au', 'hg', 'tl', 'pb', 'bi', 'po', 'at', 'rn',
    'fr', 'ra', 'ac', 'th', 'pa', 'u', 'np', 'pu', 'am', 'cm', 'bk', 'cf',
    'es', 'fm', 'md', 'no', 'lr', 'rf', 'db', 'sg', 'bh', 'hs', 'mt', 'ds',
    'rg', 'cn', 'nh', 'fl', 'mc', 'lv', 'ts', 'og',
}

ALIASES = {
    'oh': 'o',
    'nh2': 'n',
    'ch3': 'c',
    'sh': 's',
}

VALENCE = {
    'H': 1, 'B': 3, 'C': 4, 'N': 3, 'O': 2, 'F': 1, 'Si': 4, 'P': 3,
    'S': 2, 'Cl': 1, 'Br': 1, 'I': 1, 'Na': 1, 'K': 1, 'Mg': 2, 'Ca': 2,
    'Fe': 3, 'Cu': 2, 'Zn': 2,
}

BOND_ORDER = {'-': 1.0, '=': 2.0, '#': 3.0, ':': 1.5, '~': 1.0, '.': 1.0}

# Compact polyatomic ions. The fragment is expanded by the same parser, so the
# graph stays inspectable and every charge is explicit at atom level.
ION_FRAGMENTS = {
    'nh4': ('[n+1]', 1),
    'so4': ('s(=o)(=o)(- [o-1])(- [o-1])', -2),
    'no3': ('[n+1](=o)(- [o-1])(- [o-1])', -1),
    'po4': ('p(=o)(- [o-1])(- [o-1])(- [o-1])', -3),
    'co3': ('c(=o)(- [o-1])(- [o-1])', -2),
    'hco3': ('c(=o)(- [oh])(- [o-1])', -1),
}

TEMPLATES = {
    0: {
        'name': 'benzene',
        'size': 6,
        'aromatic': True,
        'elements': ['C'] * 6,
        'bonds': [(0, 1), (1, 2), (2, 3), (3, 4), (4, 5), (5, 0)],
        'attachment': 0,
    },
    1: {
        'name': 'pyridine',
        'size': 6,
        'aromatic': True,
        'elements': ['N', 'C', 'C', 'C', 'C', 'C'],
        'bonds': [(0, 1), (1, 2), (2, 3), (3, 4), (4, 5), (5, 0)],
        'attachment': 1,
    },
    2: {
        'name': 'cyclohexane',
        'size': 6,
        'aromatic': False,
        'elements': ['C'] * 6,
        'bonds': [(0, 1), (1, 2), (2, 3), (3, 4), (4, 5), (5, 0)],
        'attachment': 0,
    },
}


# Conventional formula order for compounds without carbon: metals first, then
# B, Si, C, Sb, As, P, N, H, Te, Se, S, I, Br, Cl, O, F. Carbon compounds use
# Hill order instead (C, H, then alphabetical).
FORMULA_ORDER = [
    'Fr', 'Cs', 'Rb', 'K', 'Na', 'Li', 'Ba', 'Sr', 'Ca', 'Mg', 'Be', 'Al',
    'Ti', 'Mn', 'Zn', 'Cr', 'Fe', 'Cd', 'Co', 'Ni', 'Sn', 'Pb', 'Bi', 'Cu',
    'Ag', 'Hg', 'Pt', 'Au', 'B', 'Si', 'C', 'Sb', 'As', 'P', 'N', 'H',
    'Te', 'Se', 'S', 'I', 'Br', 'Cl', 'O', 'F',
]


METALS = {
    'Li', 'Na', 'K', 'Rb', 'Cs', 'Fr', 'Be', 'Mg', 'Ca', 'Sr', 'Ba', 'Ra',
    'Al', 'Ga', 'In', 'Tl', 'Sn', 'Pb', 'Bi', 'Sc', 'Ti', 'V', 'Cr', 'Mn',
    'Fe', 'Co', 'Ni', 'Cu', 'Zn', 'Y', 'Zr', 'Nb', 'Mo', 'Tc', 'Ru', 'Rh',
    'Pd', 'Ag', 'Cd', 'Hf', 'Ta', 'W', 'Re', 'Os', 'Ir', 'Pt', 'Au', 'Hg',
    'La', 'Ce', 'Pr', 'Nd', 'Pm', 'Sm', 'Eu', 'Gd', 'Tb', 'Dy', 'Ho', 'Er',
    'Tm', 'Yb', 'Lu', 'Ac', 'Th', 'Pa', 'U', 'Np', 'Pu', 'Am', 'Cm', 'Bk',
    'Cf', 'Es', 'Fm', 'Md', 'No', 'Lr', 'Rf', 'Db', 'Sg', 'Bh', 'Hs', 'Mt',
    'Ds', 'Rg', 'Cn', 'Nh', 'Fl', 'Mc', 'Lv',
}


def _ionic_formula(counts: dict[str, int]) -> str | None:
    """Render common hydroxides and bicarbonates as M(OH)n / MHCO3."""
    if counts.get('C') == 1 and counts.get('O') == 3 and 'H' not in counts:
        metals = [key for key in counts if key not in {'C', 'O'}]
        if metals and all(key in METALS for key in metals):
            prefix = ''.join(
                key + (str(counts[key]) if counts[key] > 1 else '')
                for key in sorted(metals, key=_formula_key)
            )
            return f'{prefix}CO3'
    if counts.get('C') == 1 and counts.get('H') == 1 and counts.get('O') == 3:
        others = [key for key in counts if key not in {'C', 'H', 'O'}]
        if len(others) == 1 and others[0] in METALS:
            return f'{others[0]}HCO3'
    if counts.get('H') and counts.get('H') == counts.get('O'):
        others = [key for key in counts if key not in {'H', 'O'}]
        if len(others) == 1 and others[0] in METALS:
            number = counts['H']
            group = 'OH' if number == 1 else f'(OH){number}'
            return f'{others[0]}{group}'
    return None


def _formula_key(element: str):
    try:
        return (FORMULA_ORDER.index(element), element)
    except ValueError:
        return (len(FORMULA_ORDER), element)


class MoleculeError(ValueError):
    """Raised for malformed molecule text."""


@dataclass
class Token:
    kind: str
    value: str = ''
    position: int = 0


@dataclass
class Atom:
    id: int
    element: str
    aromatic: bool = False
    stereo: str | None = None
    ring: int | None = None
    hydrogens: int = 0
    charge: int = 0
    unpaired_e: int = 0


@dataclass
class Bond:
    a: int
    b: int
    order: float = 1.0
    aromatic: bool = False
    stereo: str | None = None
    id: int = -1


@dataclass
class Molecule:
    source: str = ''
    atoms: list[Atom] = field(default_factory=list)
    bonds: list[Bond] = field(default_factory=list)
    rings: list[dict] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        return {
            'source': self.source,
            'formula': self.formula(),
            'mass': composition.molecular_mass(self),
            'net_charge': sum(atom.charge for atom in self.atoms),
            'implicit_hydrogens': composition.implicit_hydrogens(self),
            'atoms': [
                {
                    'id': atom.id,
                    'element': atom.element,
                    'aromatic': atom.aromatic,
                    'stereo': atom.stereo,
                    'ring': atom.ring,
                    'hydrogens': atom.hydrogens,
                    'charge_formal': atom.charge,
                    'unpaired_e': atom.unpaired_e,
                    **composition.resolve_atom(atom),
                }
                for atom in self.atoms
            ],
            'bonds': [
                {
                    'a': bond.a,
                    'b': bond.b,
                    'order': bond.order,
                    'aromatic': bond.aromatic,
                    'stereo': bond.stereo,
                }
                for bond in self.bonds
            ],
            'rings': self.rings,
            'cycles': analyze_rings(self.atoms, self.bonds),
            'warnings': self.warnings,
        }

    def formula(self) -> str:
        counts: dict[str, int] = {}
        for atom in self.atoms:
            counts[atom.element] = counts.get(atom.element, 0) + 1
            if atom.hydrogens:
                counts['H'] = counts.get('H', 0) + atom.hydrogens
        ionic = _ionic_formula(counts)
        if ionic:
            return ionic
        if 'C' in counts:
            order = ['C']
            if 'H' in counts:
                order.append('H')
            order.extend(sorted(key for key in counts if key not in {'C', 'H'}))
        else:
            order = sorted(counts, key=_formula_key)
        return ''.join(
            key + (str(counts[key]) if counts[key] > 1 else '')
            for key in order
        )


def _atom_suffix_end(text: str, start: int, group_depth: int) -> int:
    """Consume ``+1``, ``-1`` or ``.`` only where it cannot be a bond."""
    if not group_depth or start >= len(text):
        return start
    character = text[start]
    if character in '+-':
        end = start + 1
        while end < len(text) and text[end].isdigit():
            end += 1
        if character == '-' and end < len(text) and (
            text[end].isalpha() or text[end] in '[('
        ):
            return start
        return end
    if character == '.':
        end = start + 1
        while end < len(text) and text[end].isdigit():
            end += 1
        if end < len(text) and (text[end].isalpha() or text[end] in '[('):
            return start
        return end
    return start


def tokenize(text: str) -> list[Token]:
    tokens = []
    position = 0
    group_depth = 0
    while position < len(text):
        character = text[position]
        if character.isspace():
            position += 1
            continue
        if character == '(':
            match = re.match(r'\(\s*(\d+)\s*\)', text[position:])
            if match:
                tokens.append(Token('template', match.group(1), position))
                position += match.end()
            else:
                tokens.append(Token('branch_open', '(', position))
                position += 1
            continue
        if character == ')':
            tokens.append(Token('branch_close', ')', position))
            position += 1
            continue
        if character == '[':
            tokens.append(Token('group_open', '[', position))
            group_depth += 1
            position += 1
            continue
        if character == ']':
            tokens.append(Token('group_close', ']', position))
            group_depth = max(0, group_depth - 1)
            position += 1
            continue
        if character == '{':
            match = re.match(r'\{\s*(\d+)\s*\}', text[position:])
            if not match:
                raise MoleculeError(f'unclosed ring label at {position}')
            tokens.append(Token('ring', match.group(1), position))
            position += match.end()
            continue
        if character in BOND_ORDER:
            tokens.append(Token('bond', character, position))
            position += 1
            continue
        if character in '^_':
            tokens.append(Token('stereo', character, position))
            position += 1
            continue
        named = re.match(r"@([A-Za-z][A-Za-z0-9_']*)(?::([A-Za-z0-9_']+))?", text[position:])
        if named:
            name, port = named.group(1), named.group(2)
            tokens.append(Token('named_template', f'{name}:{port or ""}', position))
            position += named.end()
            continue
        repeat = re.match(r'([A-Z][a-z]?)\{([0-9]+)\}', text[position:])
        if repeat and repeat.group(1).lower() in ELEMENTS:
            count = int(repeat.group(2))
            if count < 1:
                raise MoleculeError(f'repeat count must be positive at {position}')
            tokens.append(Token('repeat', f'{repeat.group(1)}:{count}', position))
            position += repeat.end()
            continue
        if group_depth:
            ion = re.match(r'([a-z][a-z0-9]{1,4})([+-]\d*)\]', text[position:])
            if ion and ion.group(1) in ION_FRAGMENTS:
                tokens.append(Token('ion', ion.group(1) + ion.group(2), position))
                position += ion.end() - 1
                continue

        matched = False
        for length in (3, 2, 1):
            candidate = text[position:position + length]
            key = candidate.lower()
            if key in ALIASES or key in ELEMENTS:
                end = _atom_suffix_end(text, position + length, group_depth)
                candidate = text[position:end]
                tokens.append(Token('atom', candidate, position))
                position = end
                matched = True
                break
        if not matched:
            raise MoleculeError(f'unexpected character {character!r} at {position}')
    return tokens


ATOM_SUFFIX_RE = re.compile(r'^(?:([+-])(\d*))?(?:\.(\d*))?$')


def _parse_atom_token(token: str) -> tuple[str, int, int]:
    """Split ``na+1`` / ``cl-1`` / ``c.`` into element, charge and radicals."""
    for length in (3, 2, 1):
        prefix = token[:length]
        key = prefix.lower()
        if key not in ALIASES and key not in ELEMENTS:
            continue
        suffix = token[length:]
        match = ATOM_SUFFIX_RE.match(suffix)
        if not match:
            continue
        if key in ALIASES:
            key = ALIASES[key]
        symbol = key[0].upper() + key[1:]
        sign, charge_digits, radical_digits = match.groups()
        charge = 0
        if sign:
            charge = int(charge_digits or '1') * (1 if sign == '+' else -1)
        radicals = int(radical_digits or '1') if match.group(0).find('.') >= 0 else 0
        return symbol, charge, radicals
    raise MoleculeError(f'unknown element or group {token!r}')


def _element_symbol(token: str) -> str:
    return _parse_atom_token(token)[0]


class Parser:
    def __init__(self, text: str):
        self.text = text
        self.tokens = tokenize(text)
        self.index = 0
        self.molecule = Molecule(source=text.strip())
        self.current: int | None = None
        self.pending_bond = 1.0
        self.pending_stereo: str | None = None
        self.ring_open: dict[int, int] = {}
        self.ring_counter = 0

    def peek(self) -> Token | None:
        return self.tokens[self.index] if self.index < len(self.tokens) else None

    def take(self) -> Token:
        token = self.peek()
        if token is None:
            raise MoleculeError('unexpected end of input')
        self.index += 1
        return token

    def parse(self) -> Molecule:
        self.parse_sequence(stop=None, attach_to=None)
        if self.ring_open:
            labels = ', '.join(str(label) for label in sorted(self.ring_open))
            raise MoleculeError(f'unclosed ring label(s): {labels}')
        self._assign_double_bond_stereo()
        self._compute_hydrogens()
        return self.molecule

    def _assign_double_bond_stereo(self) -> None:
        """Derive E/Z from ^/_ markers on the two alkene sides."""
        for bond in self.molecule.bonds:
            if bond.order != 2:
                continue
            first = self._side_stereo(bond.a, bond.b)
            second = self._side_stereo(bond.b, bond.a)
            if first and second:
                bond.stereo = 'E' if first != second else 'Z'

    def _side_stereo(self, atom_id: int, other_id: int) -> str | None:
        atom = self.molecule.atoms[atom_id]
        if atom.stereo:
            return atom.stereo
        for bond in self.molecule.bonds:
            if bond.a == atom_id and bond.b != other_id:
                return self.molecule.atoms[bond.b].stereo
            if bond.b == atom_id and bond.a != other_id:
                return self.molecule.atoms[bond.a].stereo
        return None

    def parse_sequence(self, stop: str | None, attach_to: int | None) -> int | None:
        current = attach_to
        while True:
            token = self.peek()
            if token is None:
                if stop is not None:
                    raise MoleculeError(f'expected {stop!r} before end of input')
                return current
            if stop is not None and token.kind == stop:
                self.take()
                return current
            if token.kind == 'bond':
                self.take()
                self.pending_bond = BOND_ORDER[token.value]
                if token.value == '.':
                    current = None
                continue
            if token.kind == 'stereo':
                self.take()
                self.pending_stereo = 'up' if token.value == '^' else 'down'
                continue
            if token.kind == 'named_template':
                self.take()
                name, _, port = token.value.partition(':')
                stereo = self.pending_stereo
                attachment = self._add_named_template(name, port or None, stereo)
                self._connect(current, attachment, stereo)
                current = attachment
                continue
            if token.kind == 'repeat':
                self.take()
                symbol, count = token.value.split(':', 1)
                stereo = self.pending_stereo
                first = None
                previous = current
                for index in range(int(count)):
                    atom_id = self._add_atom(
                        _element_symbol(symbol),
                        stereo=stereo if index == 0 else None,
                    )
                    self._connect(previous, atom_id, stereo if index == 0 else None)
                    if first is None:
                        first = atom_id
                    previous = atom_id
                current = previous
                continue
            if token.kind == 'ion':
                self.take()
                stereo = self.pending_stereo
                attachment, last = self._add_ion(token.value)
                self._connect(current, attachment, stereo)
                current = last
                continue
            if token.kind in {'atom'}:
                self.take()
                stereo = self.pending_stereo
                symbol, charge, unpaired_e = _parse_atom_token(token.value)
                atom_id = self._add_atom(
                    symbol,
                    stereo=stereo,
                    charge=charge,
                    unpaired_e=unpaired_e,
                )
                self._connect(current, atom_id, stereo)
                current = atom_id
                continue
            if token.kind == 'template':
                self.take()
                stereo = self.pending_stereo
                attachment = self._add_template(int(token.value), stereo)
                self._connect(current, attachment, stereo)
                current = attachment
                continue
            if token.kind == 'group_open':
                self.take()
                group_last = self.parse_sequence(stop='group_close', attach_to=current)
                if group_last is None:
                    raise MoleculeError('empty group')
                current = group_last
                continue
            if token.kind == 'branch_open':
                self.take()
                self.parse_sequence(stop='branch_close', attach_to=current)
                continue
            if token.kind == 'ring':
                self.take()
                self._ring_closure(int(token.value), current)
                continue
            raise MoleculeError(f'unexpected token {token.kind} {token.value!r} at {token.position}')

    def _add_ion(self, token: str) -> tuple[int, int]:
        match = re.match(r'^([a-z][a-z0-9]{1,4})([+-])(\d*)$', token)
        if not match:
            raise MoleculeError(f'invalid ion token {token!r}')
        name = match.group(1)
        spec = ION_FRAGMENTS.get(name)
        if spec is None:
            raise MoleculeError(f'unknown ion {name!r}')
        expected = int(match.group(3) or '1') * (1 if match.group(2) == '+' else -1)
        fragment = parse(spec[0])
        actual = sum(atom.charge for atom in fragment.atoms)
        if actual != expected or actual != spec[1]:
            raise MoleculeError(
                f'ion {name!r} has charge {actual}, expected {expected}'
            )
        offset = len(self.molecule.atoms)
        for atom in fragment.atoms:
            atom.id += offset
            self.molecule.atoms.append(atom)
        for bond in fragment.bonds:
            bond.id = len(self.molecule.bonds)
            bond.a += offset
            bond.b += offset
            self.molecule.bonds.append(bond)
        for ring in fragment.rings:
            ring = dict(ring)
            ring['atoms'] = [atom_id + offset for atom_id in ring['atoms']]
            self.molecule.rings.append(ring)
        self.molecule.warnings.extend(fragment.warnings)
        if not fragment.atoms:
            raise MoleculeError(f'ion {name!r} expanded to no atoms')
        return offset, offset + len(fragment.atoms) - 1

    def _add_atom(self, element: str, aromatic: bool = False, ring: int | None = None,
                  stereo: str | None = None, charge: int = 0,
                  unpaired_e: int = 0) -> int:
        atom_id = len(self.molecule.atoms)
        self.molecule.atoms.append(Atom(
            id=atom_id,
            element=element,
            aromatic=aromatic,
            stereo=stereo or self.pending_stereo,
            ring=ring,
            charge=charge,
            unpaired_e=unpaired_e,
        ))
        self.pending_stereo = None
        return atom_id

    def _append_bond(self, a: int, b: int, order: float, aromatic: bool,
                     stereo: str | None = None) -> None:
        self.molecule.bonds.append(Bond(
            id=len(self.molecule.bonds),
            a=a,
            b=b,
            order=order,
            aromatic=aromatic,
            stereo=stereo,
        ))

    def _connect(self, current: int | None, atom_id: int,
                 stereo: str | None = None) -> None:
        if current is None:
            self.pending_bond = 1.0
            return
        if self.pending_bond == 1.5:
            self.molecule.atoms[current].aromatic = True
            self.molecule.atoms[atom_id].aromatic = True
        self._append_bond(
            current,
            atom_id,
            self.pending_bond,
            self.pending_bond == 1.5,
            stereo,
        )
        self.pending_bond = 1.0

    def _add_named_template(self, name: str, port: str | None,
                            stereo: str | None) -> int:
        spec = template_registry.expand(name, port)
        attachment = int(spec['attachment'])
        ids = []
        for index, atom_spec in enumerate(spec['atoms']):
            ids.append(self._add_atom(
                str(atom_spec['element']),
                aromatic=bool(atom_spec.get('aromatic', False)),
                stereo=stereo if index == attachment else None,
            ))
        for bond_spec in spec['bonds']:
            a, b, order, aromatic = bond_spec
            self._append_bond(ids[int(a)], ids[int(b)], float(order), bool(aromatic))
        if spec['kind'] == 'ring':
            self.ring_counter += 1
            self.molecule.rings.append({
                'id': self.ring_counter,
                'name': name,
                'size': len(ids),
                'aromatic': all(bool(atom.get('aromatic', False)) for atom in spec['atoms']),
                'template': name,
                'atoms': ids,
            })
        return ids[attachment]

    def _add_template(self, template_id: int, stereo: str | None) -> int:
        template = TEMPLATES.get(template_id)
        if template is None:
            raise MoleculeError(f'unknown ring template ({template_id})')
        self.ring_counter += 1
        ring_id = self.ring_counter
        ids = []
        for index, element in enumerate(template['elements']):
            ids.append(self._add_atom(
                element,
                aromatic=template['aromatic'],
                ring=ring_id,
                stereo=stereo if index == template['attachment'] else None,
            ))
        for a, b in template['bonds']:
            self._append_bond(
                ids[a],
                ids[b],
                1.5 if template['aromatic'] else 1.0,
                template['aromatic'],
            )
        self.molecule.rings.append({
            'id': ring_id,
            'name': template['name'],
            'size': template['size'],
            'aromatic': template['aromatic'],
            'template': template_id,
            'atoms': ids,
        })
        return ids[template['attachment']]

    def _ring_closure(self, label: int, current: int | None) -> None:
        if current is None:
            raise MoleculeError(f'ring label {label} has no preceding atom')
        if label not in self.ring_open:
            self.ring_open[label] = current
            return
        other = self.ring_open.pop(label)
        if other == current:
            raise MoleculeError(f'ring label {label} closes on itself')
        path = self._shortest_path(other, current)
        if self.pending_bond == 1.5:
            self.molecule.atoms[current].aromatic = True
            self.molecule.atoms[other].aromatic = True
        self._append_bond(
            current,
            other,
            self.pending_bond,
            self.pending_bond == 1.5,
        )
        if path:
            self.ring_counter += 1
            self.molecule.rings.append({
                'id': self.ring_counter,
                'name': f'ring-{label}',
                'size': len(path),
                'aromatic': self.pending_bond == 1.5,
                'template': None,
                'atoms': path,
            })
        self.pending_bond = 1.0

    def _shortest_path(self, start: int, end: int) -> list[int] | None:
        """Atoms on the shortest existing path, used to size an explicit ring."""
        neighbours: dict[int, set[int]] = {atom.id: set() for atom in self.molecule.atoms}
        for bond in self.molecule.bonds:
            neighbours[bond.a].add(bond.b)
            neighbours[bond.b].add(bond.a)
        queue = [(start, [start])]
        seen = {start}
        while queue:
            node, path = queue.pop(0)
            if node == end:
                return path
            for neighbour in sorted(neighbours[node]):
                if neighbour not in seen:
                    seen.add(neighbour)
                    queue.append((neighbour, path + [neighbour]))
        return None

    def _compute_hydrogens(self) -> None:
        compute_hydrogens(self.molecule)


def compute_hydrogens(molecule: Molecule) -> None:
    """Fill ``atom.hydrogens`` from the valence table and current bonds."""
    orders = [0.0] * len(molecule.atoms)
    for bond in molecule.bonds:
        orders[bond.a] += bond.order
        orders[bond.b] += bond.order
    for atom in molecule.atoms:
        valence = VALENCE.get(atom.element, 0)
        if valence <= 0:
            atom.hydrogens = 0
            continue
        if atom.charge:
            if atom.element in METALS:
                valence = 0 if atom.charge > 0 else valence
            else:
                valence = max(0, valence + atom.charge)
        valence = max(0, valence - atom.unpaired_e)
        remainder = valence - orders[atom.id]
        atom.hydrogens = max(0, int(round(remainder)))


def parse(text: str) -> Molecule:
    return Parser(text).parse()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('molecule', help='molecule text, e.g. "c - c - n - [^oh]"')
    parser.add_argument('--json', action='store_true', help='print the graph as JSON')
    parser.add_argument('--out', type=Path, help='write JSON to this file')
    args = parser.parse_args()
    molecule = parse(args.molecule)
    payload = molecule.to_dict()
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
        print(args.out)
        return
    if args.json:
        print(json.dumps(payload, ensure_ascii=False, indent=2))
        return
    print(f"{payload['formula']}: {len(payload['atoms'])} atoms, {len(payload['bonds'])} bonds, "
          f"{len(payload['rings'])} rings, {payload['mass']} g/mol")


if __name__ == '__main__':
    main()
