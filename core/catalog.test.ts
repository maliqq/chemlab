import { describe, expect, test } from 'bun:test';
import catalog from './catalog-data.json';
import { layoutMolecule } from '../src/chemlab3d/layout';
import type { Catalog, CatalogItem } from '../src/chemlab3d/types';

const data = catalog as Catalog;

const items = data.items;

function eachItem(callback: (item: CatalogItem) => void): void {
  for (const item of items) callback(item);
}

describe('catalog data', () => {
  test('has the three layers and unique ids', () => {
    expect(data.count).toBe(101);
    expect(items).toHaveLength(101);
    expect(new Set(items.map((item) => item.id)).size).toBe(101);
    expect(items.filter((item) => item.layer === 'inorganic')).toHaveLength(43);
    expect(items.filter((item) => item.layer === 'organic')).toHaveLength(53);
    expect(items.filter((item) => item.layer === 'medicine')).toHaveLength(5);
  });

  test('every item has formula, mass, atoms and bonds', () => {
    eachItem((item) => {
      expect(item.formula.length).toBeGreaterThan(0);
      expect(item.mass).toBeGreaterThan(0);
      expect(item.atoms.length).toBeGreaterThan(0);
      expect(item.category.length).toBeGreaterThan(0);
      const atomIds = new Set(item.atoms.map((atom) => atom.id));
      expect(atomIds.size).toBe(item.atoms.length);
      for (const atom of item.atoms) {
        expect(data.elements[atom.element]).toBeDefined();
      }
      for (const bond of item.bonds) {
        expect(atomIds.has(bond.a)).toBe(true);
        expect(atomIds.has(bond.b)).toBe(true);
        expect(bond.order).toBeGreaterThan(0);
      }
    });
  });

  test('element metadata covers every atom for the click card', () => {
    expect(data.elements.H.atomic_mass).toBe(1.008);
    expect(data.elements.H.reference_isotope).toBe(1);
    expect(data.elements.C.shells).toEqual([2, 4]);
    expect(data.elements.C.nuclear_charge).toBe(6);
    expect(data.elements.C.category_ru).toBe('неметаллы');
    expect(data.elements.Fe.element_name_ru).toBe('Железо');
  });

  test('ADME descriptors are attached when available', () => {
    const aspirin = items.find((item) => item.id === 'aspirin')!;
    expect(aspirin.adme?.mw).toBeCloseTo(180.159, 2);
    expect(aspirin.adme?.clogp).toBeCloseTo(1.31, 2);
    expect(aspirin.adme?.hbd).toBe(1);
    expect(aspirin.adme?.hba).toBe(3);
    expect(aspirin.adme?.tpsa).toBeCloseTo(63.6, 1);
    expect(aspirin.adme?.rotatable_bonds).toBe(2);
    expect(aspirin.adme?.lipinski_pass).toBe(true);
  });

  test('water and benzene stay the reference examples', () => {
    const water = items.find((item) => item.id === 'water')!;
    expect(water.formula).toBe('H2O');
    expect(water.atoms).toHaveLength(1);
    expect(water.atoms[0].hydrogens).toBe(2);
    const benzene = items.find((item) => item.id === 'benzene')!;
    expect(benzene.formula).toBe('C6H6');
    expect(benzene.cycles).toHaveLength(1);
    expect(benzene.cycles[0].size).toBe(6);
    expect(benzene.cycles[0].aromatic).toBe(true);
    expect(items.find((item) => item.id === 'aspirin')?.layer).toBe('medicine');
  });
});

describe('3D layout', () => {
  test('lays out every atom and hydrogen with finite coordinates', () => {
    eachItem((item) => {
      const layout = layoutMolecule(item);
      expect(layout.positions.size).toBe(item.atoms.length);
      expect(layout.radius).toBeGreaterThan(0);
      const expectedHydrogens = item.atoms.reduce(
        (sum, atom) => sum + atom.hydrogens,
        0,
      );
      expect(layout.hydrogens).toHaveLength(expectedHydrogens);
      const points = [
        ...layout.positions.values(),
        ...layout.hydrogens.map((hydrogen) => hydrogen.position),
      ];
      for (const point of points) {
        expect(Number.isFinite(point.x)).toBe(true);
        expect(Number.isFinite(point.y)).toBe(true);
        expect(Number.isFinite(point.z)).toBe(true);
      }
    });
  });

  test('bond lengths stay near the ball-and-stick rest length', () => {
    eachItem((item) => {
      const layout = layoutMolecule(item);
      for (const bond of item.bonds) {
        const a = layout.positions.get(bond.a)!;
        const b = layout.positions.get(bond.b)!;
        const distance = Math.hypot(a.x - b.x, a.y - b.y, a.z - b.z);
        expect(distance).toBeGreaterThan(1.2);
        expect(distance).toBeLessThan(2.6);
      }
    });
  });

  test('cycles stay planar and atoms do not coincide', () => {
    eachItem((item) => {
      const layout = layoutMolecule(item);
      for (const cycle of item.cycles) {
        const zs = cycle.atoms.map((id) => layout.positions.get(id)!.z);
        expect(Math.max(...zs) - Math.min(...zs)).toBeLessThan(1e-6);
      }
      const positions = [...layout.positions.values()];
      for (let i = 0; i < positions.length; i += 1) {
        for (let j = i + 1; j < positions.length; j += 1) {
          const distance = Math.hypot(
            positions[i].x - positions[j].x,
            positions[i].y - positions[j].y,
            positions[i].z - positions[j].z,
          );
          expect(distance).toBeGreaterThan(0.4);
        }
      }
    });
  });
});

function distance(a: { x: number; y: number; z: number }, b: { x: number; y: number; z: number }): number {
  return Math.hypot(a.x - b.x, a.y - b.y, a.z - b.z);
}

function angle(a: { x: number; y: number; z: number }, b: { x: number; y: number; z: number }, c: { x: number; y: number; z: number }): number {
  const u = { x: a.x - b.x, y: a.y - b.y, z: a.z - b.z };
  const v = { x: c.x - b.x, y: c.y - b.y, z: c.z - b.z };
  const cosine = (u.x * v.x + u.y * v.y + u.z * v.z) /
    (Math.hypot(u.x, u.y, u.z) * Math.hypot(v.x, v.y, v.z));
  return (Math.acos(Math.max(-1, Math.min(1, cosine))) * 180) / Math.PI;
}

describe('geometry.yml drives the 3D layout', () => {
  test('water keeps 0.958 A O-H bonds and a 104.5 degree H-O-H angle', () => {
    const water = items.find((item) => item.id === 'water')!;
    expect(water.geometry?.centers).toHaveLength(1);
    const layout = layoutMolecule(water);
    const oxygen = layout.positions.get(0)!;
    expect(layout.hydrogens).toHaveLength(2);
    for (const hydrogen of layout.hydrogens) {
      expect(distance(oxygen, hydrogen.position)).toBeCloseTo(0.958, 2);
    }
    expect(angle(layout.hydrogens[0].position, oxygen, layout.hydrogens[1].position)).toBeCloseTo(104.5, 0);
  });

  test('methane uses 1.087 A C-H bonds and tetrahedral angles', () => {
    const methane = items.find((item) => item.id === 'methane')!;
    const layout = layoutMolecule(methane);
    const carbon = layout.positions.get(0)!;
    for (const hydrogen of layout.hydrogens) {
      expect(distance(carbon, hydrogen.position)).toBeCloseTo(1.087, 2);
    }
    expect(angle(layout.hydrogens[0].position, carbon, layout.hydrogens[1].position)).toBeCloseTo(109.47, 0);
  });

  test('benzene uses 1.397 A aromatic bonds and 120 degree angles', () => {
    const benzene = items.find((item) => item.id === 'benzene')!;
    const layout = layoutMolecule(benzene);
    for (let index = 0; index < 6; index += 1) {
      const a = layout.positions.get(index)!;
      const b = layout.positions.get((index + 1) % 6)!;
      expect(distance(a, b)).toBeCloseTo(1.397, 2);
    }
    const previous = layout.positions.get(5)!;
    const current = layout.positions.get(0)!;
    const next = layout.positions.get(1)!;
    expect(angle(previous, current, next)).toBeCloseTo(120, 0);
  });
});
