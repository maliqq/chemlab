export type CatalogAtom = {
  id: number;
  element: string;
  aromatic: boolean;
  hydrogens: number;
};

export type CatalogBond = {
  a: number;
  b: number;
  order: number;
  aromatic: boolean;
};

export type CatalogCycle = {
  atoms: number[];
  size: number;
  aromatic: boolean;
};

export type GeometryPeer = {
  name: string;
  index?: number;
  slot?: string;
  element: string;
  length_a: number;
};

export type GeometryAngle = { between: string[]; degrees: number };

export type GeometryCenter = {
  atom: string;
  index: number;
  peers: GeometryPeer[];
  angles?: GeometryAngle[] | string;
  context?: Record<string, unknown>;
};

export type CatalogGeometry = {
  centers: GeometryCenter[];
};

export type CatalogAdme = {
  mw: number;
  clogp: number;
  hbd: number;
  hba: number;
  tpsa: number;
  rotatable_bonds: number;
  lipinski_pass: boolean;
};

export type CatalogItem = {
  id: string;
  name: string;
  name_ru: string;
  formula: string;
  mass: number;
  category: string;
  layer: 'inorganic' | 'organic' | 'medicine';
  source: 'molecule' | 'medicine';
  syntax: string;
  note?: string;
  atoms: CatalogAtom[];
  bonds: CatalogBond[];
  cycles: CatalogCycle[];
  geometry?: CatalogGeometry;
  adme?: CatalogAdme;
};

export type CatalogElement = {
  number: number;
  element_name: string;
  element_name_ru: string;
  category: string;
  category_ru: string;
  atomic_mass: number;
  reference_isotope: number;
  neutrons: number;
  shells: number[];
  shell_count: number;
  nuclear_charge: number;
  electron_configuration: string;
};

export type Catalog = {
  count: number;
  elements: Record<string, CatalogElement>;
  items: CatalogItem[];
};

export type PickedAtom = {
  id: number;
  element: string;
  hydrogens: number;
  parent?: number;
};

export type Point = { x: number; y: number; z: number };

export type Hydrogen = { parent: number; position: Point };

export type Layout = {
  positions: Map<number, Point>;
  hydrogens: Hydrogen[];
  radius: number;
};
