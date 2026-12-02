import { describe, expect, test } from 'bun:test';
import catalog from './catalog-data.json';
import { layoutMolecule } from '../../src/chemlab3d/layout';
import type { Catalog, CatalogItem } from '../../src/chemlab3d/types';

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
