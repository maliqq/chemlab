"""Named template registry (``templates.yml``).

Templates are pragmas: they expand to atoms and bonds, then normal ring
perception runs on the resulting graph. YAML records can refer to a template by
name; the molecule DSL can use ``@name`` or ``@name:port``.
"""

from __future__ import annotations

import json
import re
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DEFAULT_FILE = ROOT / 'templates.yml'
ITEM_RE = re.compile(r'^\s*-\s+([a-z_]+):\s*(.*)$')
FIELD_RE = re.compile(r'^\s+([a-z_]+):\s*(.*)$')


def _value(text: str):
    text = text.strip()
    if not text:
        return None
    if text.startswith('"') and text.endswith('"'):
        return json.loads(text)
    if text.startswith("'") and text.endswith("'"):
        return text[1:-1]
    if text.startswith('[') or text.startswith('{'):
        return json.loads(text)
    if text in {'true', 'false'}:
        return text == 'true'
    return text


def load(path: Path = DEFAULT_FILE) -> dict[str, dict]:
    templates: dict[str, dict] = {}
    current: dict | None = None
    in_templates = False
    for raw in path.read_text(encoding='utf-8').splitlines():
        line = raw.rstrip()
        if not line.strip() or line.lstrip().startswith('#'):
            continue
        if line.strip() == 'templates:':
            in_templates = True
            continue
        if not in_templates:
            continue
        match = ITEM_RE.match(line)
        if match:
            if current is not None:
                templates[current['id']] = current
            current = {match.group(1): _value(match.group(2))}
            continue
        match = FIELD_RE.match(line)
        if match and current is not None:
            current[match.group(1)] = _value(match.group(2))
    if current is not None:
        templates[current['id']] = current
    for key, template in templates.items():
        template.setdefault('kind', 'ring')
        template.setdefault('ports', [{'name': '1', 'atom': 0}])
        template.setdefault('bonds', [])
        template.setdefault('atoms', [])
    return templates


@lru_cache(maxsize=1)
def registry() -> dict[str, dict]:
    return load()


def get(name: str) -> dict:
    templates = registry()
    if name not in templates:
        raise KeyError(f'unknown template {name!r}')
    return templates[name]


def port_atom(name: str, port: str | None = None) -> tuple[dict, int]:
    template = get(name)
    ports = template['ports']
    if not ports:
        raise ValueError(f'template {name!r} has no ports')
    if port is None:
        return template, int(ports[0]['atom'])
    for item in ports:
        if str(item['name']) == str(port):
            return template, int(item['atom'])
    available = ', '.join(str(item['name']) for item in ports)
    raise ValueError(f'template {name!r} has no port {port!r}; available: {available}')


def expand(name: str, port: str | None = None) -> dict:
    template, attachment = port_atom(name, port)
    return {
        'id': name,
        'kind': template['kind'],
        'atoms': template['atoms'],
        'bonds': template['bonds'],
        'ports': template['ports'],
        'attachment': attachment,
    }
