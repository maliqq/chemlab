export type ElementStyle = {
  color: string;
  radius: number;
};

const STYLES: Record<string, ElementStyle> = {
  H: { color: '#e8eef4', radius: 0.3 },
  B: { color: '#e88bb0', radius: 0.42 },
  C: { color: '#52647c', radius: 0.47 },
  N: { color: '#4f7dff', radius: 0.45 },
  O: { color: '#ff5a5f', radius: 0.44 },
  F: { color: '#59c3a0', radius: 0.38 },
  Na: { color: '#8d6ad8', radius: 0.5 },
  Mg: { color: '#7fae9b', radius: 0.48 },
  Al: { color: '#9aa8b8', radius: 0.48 },
  Si: { color: '#c9b06b', radius: 0.47 },
  P: { color: '#ff9f1c', radius: 0.48 },
  S: { color: '#ffd23f', radius: 0.49 },
  Cl: { color: '#45b36b', radius: 0.43 },
  K: { color: '#a06ad8', radius: 0.52 },
  Ca: { color: '#6fbf9a', radius: 0.5 },
  Fe: { color: '#d08a4a', radius: 0.49 },
  Cu: { color: '#d07a4a', radius: 0.49 },
  Zn: { color: '#9aa8b8', radius: 0.48 },
  Br: { color: '#c07a3e', radius: 0.46 },
  Ag: { color: '#c3cfdd', radius: 0.5 },
  I: { color: '#9a6ad0', radius: 0.49 },
  Ba: { color: '#7fae9b', radius: 0.52 },
};

export function elementStyle(symbol: string): ElementStyle {
  return STYLES[symbol] ?? { color: '#8fa3bb', radius: 0.46 };
}

export function elementColor(symbol: string): string {
  return elementStyle(symbol).color;
}
