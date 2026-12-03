"""Optional scientific adapters for the canonical IR.

Adapters are deliberately outside the stdlib contour: importing this package
must not import RDKit, Astropy, SciPy or any other heavy dependency. Individual
bridges import their library lazily and expose the same small contract.
"""

from __future__ import annotations

from typing import Protocol


class AdapterUnavailable(RuntimeError):
    """The optional scientific library behind an adapter is not installed."""


class SciAdapter(Protocol):
    name: str
    domain: str

    def check_ir(self, document: dict) -> list[str]:
        ...

    def enrich(self, document: dict, with_3d: bool = True) -> dict:
        ...
