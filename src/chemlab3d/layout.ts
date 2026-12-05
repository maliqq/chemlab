import type { CatalogItem, Hydrogen, Layout, Point } from './types';

const DEFAULT_BOND = 1.55;
const ANGLE_SPRING = 0.2;
const REPULSION = 0.1;
const SPRING = 0.5;
const STEP = 0.1;
const ITERATIONS = 420;
const GOLDEN_ANGLE = Math.PI * (3 - Math.sqrt(5));

const unit = (point: Point): Point => {
  const length = Math.hypot(point.x, point.y, point.z) || 1;
  return { x: point.x / length, y: point.y / length, z: point.z / length };
};

const subtract = (a: Point, b: Point): Point => ({
  x: a.x - b.x,
  y: a.y - b.y,
  z: a.z - b.z,
});

const dot = (a: Point, b: Point): number => a.x * b.x + a.y * b.y + a.z * b.z;

const FIBONACCI: Point[] = Array.from({ length: 192 }, (_, index) => {
  const y = 1 - (2 * index) / 191;
  const radius = Math.sqrt(Math.max(0, 1 - y * y));
  const angle = GOLDEN_ANGLE * index;
  return { x: Math.cos(angle) * radius, y, z: Math.sin(angle) * radius };
});

const scale = (point: Point, factor: number): Point => ({
  x: point.x * factor,
  y: point.y * factor,
  z: point.z * factor,
});

const SHAPE_ANGLES: Record<string, number> = {
  linear: 180,
  trigonal_planar: 120,
  tetrahedral: 109.471,
  trigonal_pyramidal: 107,
  bent: 104.5,
  octahedral: 90,
};

type AngleTerm = { center: number; first: number; second: number; degrees: number };

type GeometryInfo = {
  bondLength: Map<string, number>;
  hydrogenLength: Map<number, number>;
  hydrogenAngle: Map<number, number>;
  angles: AngleTerm[];
};

const pairKey = (a: number, b: number): string =>
  a < b ? `${a}:${b}` : `${b}:${a}`;

function geometryInfo(item: CatalogItem): GeometryInfo {
  const info: GeometryInfo = {
    bondLength: new Map(),
    hydrogenLength: new Map(),
    hydrogenAngle: new Map(),
    angles: [],
  };
  for (const center of item.geometry?.centers ?? []) {
    const peers = center.peers ?? [];
    const heavy = peers.filter((peer) => typeof peer.index === 'number');
    const hydrogenPeers = peers.filter((peer) => peer.slot);
    for (const peer of heavy) {
      info.bondLength.set(pairKey(center.index, peer.index!), peer.length_a);
    }
    if (hydrogenPeers.length) {
      const total = hydrogenPeers.reduce((sum, peer) => sum + peer.length_a, 0);
      info.hydrogenLength.set(center.index, total / hydrogenPeers.length);
    }

    const explicit = Array.isArray(center.angles) ? center.angles : [];
    if (explicit.length) {
      for (const angle of explicit) {
        const first = peers.find((peer) => peer.name === angle.between[0]);
        const second = peers.find((peer) => peer.name === angle.between[1]);
        if (!first || !second) continue;
        if (typeof first.index === 'number' && typeof second.index === 'number') {
          info.angles.push({
            center: center.index,
            first: first.index,
            second: second.index,
            degrees: angle.degrees,
          });
        } else if (first.slot && second.slot) {
          info.hydrogenAngle.set(center.index, angle.degrees);
        }
      }
    } else {
      const shape =
        typeof center.angles === 'string'
          ? center.angles
          : (center.context?.shape as string | undefined);
      const degrees = shape ? SHAPE_ANGLES[shape] : undefined;
      if (degrees) {
        for (let i = 0; i < heavy.length; i += 1) {
          for (let j = i + 1; j < heavy.length; j += 1) {
            info.angles.push({
              center: center.index,
              first: heavy[i].index!,
              second: heavy[j].index!,
              degrees,
            });
          }
        }
        if (hydrogenPeers.length >= 2) {
          info.hydrogenAngle.set(center.index, degrees);
        }
      }
    }
  }
  return info;
}

function restLength(info: GeometryInfo, a: number, b: number): number {
  return info.bondLength.get(pairKey(a, b)) ?? DEFAULT_BOND;
}

function cycleLength(info: GeometryInfo, cycle: { atoms: number[] }): number {
  let total = 0;
  for (let index = 0; index < cycle.atoms.length; index += 1) {
    const a = cycle.atoms[index];
    const b = cycle.atoms[(index + 1) % cycle.atoms.length];
    total += restLength(info, a, b);
  }
  return total / Math.max(cycle.atoms.length, 1);
}

function initialPositions(item: CatalogItem, info: GeometryInfo): Map<number, Point> {
  const positions = new Map<number, Point>();
  const ringOf = new Map<number, number>();
  item.cycles.forEach((cycle, cycleIndex) =>
    cycle.atoms.forEach((id) => ringOf.set(id, cycleIndex)),
  );
  const centers = item.cycles.map((_, index) => ({
    x: (index - (item.cycles.length - 1) / 2) * 4.4,
    y: 0,
    z: 0,
  }));

  item.atoms.forEach((atom, index) => {
    const cycleIndex = ringOf.get(atom.id);
    if (cycleIndex !== undefined) {
      const cycle = item.cycles[cycleIndex];
      const slot = cycle.atoms.indexOf(atom.id);
      const radius =
        cycleLength(info, cycle) /
        (2 * Math.sin(Math.PI / Math.max(cycle.atoms.length, 3)));
      const angle = (2 * Math.PI * slot) / cycle.atoms.length;
      positions.set(atom.id, {
        x: centers[cycleIndex].x + radius * Math.cos(angle),
        y: centers[cycleIndex].y + radius * Math.sin(angle),
        z: 0,
      });
      return;
    }
    const y = 1 - (2 * index) / Math.max(item.atoms.length - 1, 1);
    const radius = Math.sqrt(Math.max(0, 1 - y * y));
    positions.set(atom.id, {
      x: Math.cos(GOLDEN_ANGLE * index) * radius * 2.8,
      y: y * 2.8,
      z: Math.sin(GOLDEN_ANGLE * index) * radius * 2.8,
    });
  });
  return positions;
}

function relax(item: CatalogItem, positions: Map<number, Point>, info: GeometryInfo): void {
  const ids = item.atoms.map((atom) => atom.id);

  for (let iteration = 0; iteration < ITERATIONS; iteration += 1) {
    const forces = new Map<number, Point>();
    ids.forEach((id) => forces.set(id, { x: 0, y: 0, z: 0 }));
    const force = (id: number): Point => forces.get(id)!;
    const position = (id: number): Point => positions.get(id)!;

    for (let i = 0; i < ids.length; i += 1) {
      for (let j = i + 1; j < ids.length; j += 1) {
        const a = position(ids[i]);
        const b = position(ids[j]);
        const dx = b.x - a.x;
        const dy = b.y - a.y;
        const dz = b.z - a.z;
        const distance = Math.hypot(dx, dy, dz) || 0.05;
        const magnitude = REPULSION / Math.max(distance * distance, 0.1);
        const ux = dx / distance;
        const uy = dy / distance;
        const uz = dz / distance;
        const fa = force(ids[i]);
        const fb = force(ids[j]);
        fa.x -= ux * magnitude;
        fa.y -= uy * magnitude;
        fa.z -= uz * magnitude;
        fb.x += ux * magnitude;
        fb.y += uy * magnitude;
        fb.z += uz * magnitude;
      }
    }

    for (const bond of item.bonds) {
      const a = position(bond.a);
      const b = position(bond.b);
      const dx = b.x - a.x;
      const dy = b.y - a.y;
      const dz = b.z - a.z;
      const distance = Math.hypot(dx, dy, dz) || 0.05;
      const magnitude = (distance - restLength(info, bond.a, bond.b)) * SPRING;
      const ux = dx / distance;
      const uy = dy / distance;
      const uz = dz / distance;
      const fa = force(bond.a);
      const fb = force(bond.b);
      fa.x += ux * magnitude;
      fa.y += uy * magnitude;
      fa.z += uz * magnitude;
      fb.x -= ux * magnitude;
      fb.y -= uy * magnitude;
      fb.z -= uz * magnitude;
    }

    for (const term of info.angles) {
      const center = position(term.center);
      const first = position(term.first);
      const second = position(term.second);
      const u = unit(subtract(first, center));
      const v = unit(subtract(second, center));
      const cosine = Math.max(-1, Math.min(1, dot(u, v)));
      const theta = Math.acos(cosine);
      const sine = Math.max(Math.sin(theta), 1e-3);
      const delta = theta - (term.degrees * Math.PI) / 180;
      if (Math.abs(delta) < 1e-10) continue;
      const firstRadius = Math.max(Math.hypot(first.x - center.x, first.y - center.y, first.z - center.z), 1e-3);
      const secondRadius = Math.max(Math.hypot(second.x - center.x, second.y - center.y, second.z - center.z), 1e-3);
      const firstForce = scale(subtract(v, scale(u, cosine)), (ANGLE_SPRING * delta) / (firstRadius * sine));
      const secondForce = scale(subtract(u, scale(v, cosine)), (ANGLE_SPRING * delta) / (secondRadius * sine));
      const forceFirst = force(term.first);
      const forceSecond = force(term.second);
      forceFirst.x += firstForce.x;
      forceFirst.y += firstForce.y;
      forceFirst.z += firstForce.z;
      forceSecond.x += secondForce.x;
      forceSecond.y += secondForce.y;
      forceSecond.z += secondForce.z;
    }

    const centroid = { x: 0, y: 0, z: 0 };
    ids.forEach((id) => {
      const point = position(id);
      centroid.x += point.x;
      centroid.y += point.y;
      centroid.z += point.z;
    });
    centroid.x /= ids.length;
    centroid.y /= ids.length;
    centroid.z /= ids.length;

    for (const atom of item.atoms) {
      const point = position(atom.id);
      const itemForce = force(atom.id);
      itemForce.x -= point.x * 0.004;
      itemForce.y -= point.y * 0.004;
      itemForce.z -= point.z * 0.004;
      if (item.cycles.length) {
        itemForce.x += (centroid.x - point.x) * 0.01;
        itemForce.y += (centroid.y - point.y) * 0.01;
        itemForce.z += (centroid.z - point.z) * 0.01;
      }
      const magnitude = Math.hypot(itemForce.x, itemForce.y, itemForce.z);
      const scale = magnitude > 0.9 ? 0.9 / magnitude : 1;
      point.x += itemForce.x * STEP * scale;
      point.y += itemForce.y * STEP * scale;
      point.z += itemForce.z * STEP * scale;
    }

    for (const cycle of item.cycles) {
      const centroidX =
        cycle.atoms.reduce((sum, id) => sum + position(id).x, 0) /
        cycle.atoms.length;
      const centroidY =
        cycle.atoms.reduce((sum, id) => sum + position(id).y, 0) /
        cycle.atoms.length;
      const radius =
        cycleLength(info, cycle) /
        (2 * Math.sin(Math.PI / Math.max(cycle.atoms.length, 3)));
      cycle.atoms.forEach((id, slot) => {
        const angle = (2 * Math.PI * slot) / cycle.atoms.length;
        positions.set(id, {
          x: centroidX + radius * Math.cos(angle),
          y: centroidY + radius * Math.sin(angle),
          z: 0,
        });
      });
    }
  }
}

function hydrogens(
  item: CatalogItem,
  positions: Map<number, Point>,
  info: GeometryInfo,
): Hydrogen[] {
  const result: Hydrogen[] = [];
  const heavy = [...positions.values()];

  for (const atom of item.atoms) {
    if (atom.hydrogens <= 0) continue;
    const origin = positions.get(atom.id)!;
    const hydrogenLength = info.hydrogenLength.get(atom.id) ?? 1.05;
    const angleTarget = info.hydrogenAngle.get(atom.id);
    const targetCosine = angleTarget === undefined ? -1 / 3 : Math.cos((angleTarget * Math.PI) / 180);
    const bonds = item.bonds
      .filter((bond) => bond.a === atom.id || bond.b === atom.id)
      .map((bond) => {
        const other = positions.get(bond.a === atom.id ? bond.b : bond.a)!;
        return unit(subtract(other, origin));
      });
    const chosen: Point[] = [];

    for (let slot = 0; slot < atom.hydrogens; slot += 1) {
      let best = FIBONACCI[0];
      let bestScore = -Infinity;
      for (const candidate of FIBONACCI) {
        let score = 0;
        for (const direction of bonds) {
          score -= 6 * Math.max(0, dot(candidate, direction));
        }
        for (const direction of chosen) {
          const target = targetCosine;
          const angle = dot(candidate, direction);
          score -= 8 * (angle - target) * (angle - target);
        }
        const hx = origin.x + candidate.x * hydrogenLength;
        const hy = origin.y + candidate.y * hydrogenLength;
        const hz = origin.z + candidate.z * hydrogenLength;
        for (const point of heavy) {
          const distance =
            (hx - point.x) ** 2 + (hy - point.y) ** 2 + (hz - point.z) ** 2;
          score -= 0.5 / Math.max(distance, 0.1);
        }
        if (score > bestScore) {
          bestScore = score;
          best = candidate;
        }
      }
      chosen.push(best);
      result.push({
        parent: atom.id,
        position: {
          x: origin.x + best.x * hydrogenLength,
          y: origin.y + best.y * hydrogenLength,
          z: origin.z + best.z * hydrogenLength,
        },
      });
    }
  }
  return result;
}

function center(
  positions: Map<number, Point>,
  hydrogensList: Hydrogen[],
): number {
  const all = [
    ...positions.values(),
    ...hydrogensList.map((item) => item.position),
  ];
  const centroid = { x: 0, y: 0, z: 0 };
  positions.forEach((point) => {
    centroid.x += point.x;
    centroid.y += point.y;
    centroid.z += point.z;
  });
  const count = Math.max(positions.size, 1);
  centroid.x /= count;
  centroid.y /= count;
  centroid.z /= count;

  let radius = 0;
  for (const point of all) {
    point.x -= centroid.x;
    point.y -= centroid.y;
    point.z -= centroid.z;
    radius = Math.max(radius, Math.hypot(point.x, point.y, point.z));
  }
  return radius;
}

export function layoutMolecule(item: CatalogItem): Layout {
  const info = geometryInfo(item);
  const positions = initialPositions(item, info);
  relax(item, positions, info);
  const hydrogensList = hydrogens(item, positions, info);
  const radius = center(positions, hydrogensList);
  return { positions, hydrogens: hydrogensList, radius };
}
