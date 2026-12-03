import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import {
  CSS2DObject,
  CSS2DRenderer,
} from 'three/addons/renderers/CSS2DRenderer.js';
import { elementStyle } from './elements';
import { layoutMolecule } from './layout';
import { createTumbler } from './motion';
import type { CatalogItem, PickedAtom, Point } from './types';

export type AtomPickHandler = (atom: PickedAtom) => void;

export type MoleculeViewer = {
  show: (item: CatalogItem) => void;
  setOrientation: (yaw: number, pitch: number, roll: number) => void;
  getOrientation: () => { yaw: number; pitch: number; roll: number };
  tumble: (deltaSeconds: number) => void;
  resetTumble: () => void;
  setLabelsVisible: (visible: boolean) => void;
  onPick: (handler: AtomPickHandler) => void;
  resetCamera: () => void;
  render: () => void;
  dispose: () => void;
};

const UP = new THREE.Vector3(0, 1, 0);

function toVector(point: Point): THREE.Vector3 {
  return new THREE.Vector3(point.x, point.y, point.z);
}

function offsetDirection(a: THREE.Vector3, b: THREE.Vector3): THREE.Vector3 {
  const axis = b.clone().sub(a).normalize();
  let perpendicular = new THREE.Vector3().crossVectors(axis, UP);
  if (perpendicular.lengthSq() < 1e-6) {
    perpendicular = new THREE.Vector3().crossVectors(
      axis,
      new THREE.Vector3(1, 0, 0),
    );
  }
  return perpendicular.normalize();
}

export function createMoleculeViewer(host: HTMLElement): MoleculeViewer {
  const scene = new THREE.Scene();
  const camera = new THREE.PerspectiveCamera(38, 1, 0.01, 1000);
  const renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true });
  renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
  renderer.setClearColor(0x000000, 0);
  renderer.outputColorSpace = THREE.SRGBColorSpace;
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.toneMappingExposure = 1.06;
  renderer.domElement.setAttribute('aria-hidden', 'true');
  host.append(renderer.domElement);

  const labelRenderer = new CSS2DRenderer();
  labelRenderer.domElement.className = 'label-layer';
  labelRenderer.domElement.setAttribute('aria-hidden', 'true');
  host.append(labelRenderer.domElement);

  scene.add(new THREE.AmbientLight('#ffffff', 0.55));
  const key = new THREE.DirectionalLight('#ffffff', 2.1);
  key.position.set(6, 9, 7);
  scene.add(key);
  const fill = new THREE.DirectionalLight('#4f7dff', 1.1);
  fill.position.set(-7, -3, 5);
  scene.add(fill);
  const rim = new THREE.DirectionalLight('#ff5a5f', 0.75);
  rim.position.set(0, 2, -9);
  scene.add(rim);

  const group = new THREE.Group();
  group.rotation.order = 'YXZ';
  scene.add(group);
  const tumbler = createTumbler();
  const orientationEuler = new THREE.Euler(0, 0, 0, 'YXZ');

  const labels: CSS2DObject[] = [];
  const atomMeshes: THREE.Mesh[] = [];
  const raycaster = new THREE.Raycaster();
  const pointer = new THREE.Vector2();
  let pickHandler: AtomPickHandler | null = null;
  const pointerDown = { x: 0, y: 0 };

  const controls = new OrbitControls(camera, renderer.domElement);
  controls.enableDamping = true;
  controls.dampingFactor = 0.08;
  controls.enablePan = false;
  controls.rotateSpeed = 0.8;
  controls.zoomSpeed = 0.8;
  controls.minPolarAngle = 0.08;
  controls.maxPolarAngle = Math.PI - 0.08;

  const sphere = new THREE.SphereGeometry(1, 28, 18);
  const atomMaterials = new Map<string, THREE.MeshStandardMaterial>();
  const bondMaterial = new THREE.MeshStandardMaterial({
    color: '#93a4bb',
    roughness: 0.4,
    metalness: 0.18,
  });
  const aromaticMaterial = new THREE.MeshStandardMaterial({
    color: '#7086a3',
    roughness: 0.4,
    metalness: 0.2,
  });
  const hydrogenMaterial = new THREE.MeshStandardMaterial({
    color: '#dfe7f1',
    roughness: 0.36,
    metalness: 0.04,
  });

  const atomMaterial = (symbol: string): THREE.MeshStandardMaterial => {
    const color = elementStyle(symbol).color;
    const existing = atomMaterials.get(color);
    if (existing) return existing;
    const material = new THREE.MeshStandardMaterial({
      color,
      roughness: 0.34,
      metalness: 0.08,
      emissive: color,
      emissiveIntensity: 0.05,
    });
    atomMaterials.set(color, material);
    return material;
  };

  const addCylinder = (
    a: THREE.Vector3,
    b: THREE.Vector3,
    radius: number,
    material: THREE.MeshStandardMaterial,
    offset = new THREE.Vector3(),
  ): void => {
    const delta = b.clone().sub(a);
    const length = delta.length();
    if (length < 1e-6) return;
    const geometry = new THREE.CylinderGeometry(
      radius,
      radius,
      length,
      10,
      1,
      false,
    );
    const mesh = new THREE.Mesh(geometry, material);
    mesh.position.copy(a).add(b).multiplyScalar(0.5).add(offset);
    mesh.quaternion.setFromUnitVectors(UP, delta.normalize());
    group.add(mesh);
  };

  const addBond = (
    a: THREE.Vector3,
    b: THREE.Vector3,
    order: number,
    aromatic: boolean,
  ): void => {
    const multi = order >= 1.9 || aromatic;
    const material = aromatic ? aromaticMaterial : bondMaterial;
    if (!multi) {
      addCylinder(a, b, 0.075, material);
      return;
    }
    const direction = offsetDirection(a, b);
    const offsets = order >= 2.9 ? [-1, 0, 1] : [-1, 1];
    const radius = order >= 2.9 ? 0.042 : 0.045;
    for (const offset of offsets) {
      addCylinder(
        a,
        b,
        radius,
        material,
        direction.clone().multiplyScalar(offset * 0.095),
      );
    }
  };

  const defaultPosition = new THREE.Vector3(0, 0, 8);

  const fitCamera = (radius: number): void => {
    const safeRadius = Math.max(radius + 0.65, 0.9);
    const distance =
      (safeRadius / Math.sin(THREE.MathUtils.degToRad(camera.fov) / 2)) * 1.16;
    defaultPosition.set(0, safeRadius * 0.16, distance);
    camera.position.copy(defaultPosition);
    camera.near = Math.max(distance / 200, 0.01);
    camera.far = distance * 12;
    camera.updateProjectionMatrix();
    controls.target.set(0, 0, 0);
    controls.minDistance = distance * 0.42;
    controls.maxDistance = distance * 2.4;
    controls.update();
  };

  const atomLabel = (
    symbol: string,
    position: THREE.Vector3,
    hydrogen: boolean,
  ): void => {
    const element = document.createElement('div');
    element.className = hydrogen ? 'atom-label is-hydrogen' : 'atom-label';
    element.textContent = symbol;
    element.style.setProperty('--atom-color', elementStyle(symbol).color);
    const label = new CSS2DObject(element);
    label.position.copy(position);
    group.add(label);
    labels.push(label);
  };

  const clear = (): void => {
    for (const label of labels) label.element.remove();
    labels.length = 0;
    atomMeshes.length = 0;
    for (const child of [...group.children]) {
      group.remove(child);
      const mesh = child as THREE.Mesh;
      if (mesh.geometry && mesh.geometry !== sphere) mesh.geometry.dispose();
    }
  };

  const show = (item: CatalogItem): void => {
    clear();
    const model = layoutMolecule(item);
    const positions = new Map<number, THREE.Vector3>();
    model.positions.forEach((point, id) => {
      positions.set(id, toVector(point));
    });

    for (const atom of item.atoms) {
      const position = positions.get(atom.id);
      if (!position) continue;
      const style = elementStyle(atom.element);
      const mesh = new THREE.Mesh(sphere, atomMaterial(atom.element));
      mesh.position.copy(position);
      mesh.scale.setScalar(style.radius);
      mesh.userData.atom = {
        id: atom.id,
        element: atom.element,
        hydrogens: atom.hydrogens,
      } satisfies PickedAtom;
      group.add(mesh);
      atomMeshes.push(mesh);
      atomLabel(atom.element, position, atom.element === 'H');
    }

    for (const bond of item.bonds) {
      const a = positions.get(bond.a);
      const b = positions.get(bond.b);
      if (!a || !b) continue;
      addBond(a, b, bond.order, bond.aromatic);
    }

    const labelHydrogens = model.hydrogens.length <= 12;
    model.hydrogens.forEach((hydrogen, index) => {
      const parent = positions.get(hydrogen.parent);
      if (!parent) return;
      const position = toVector(hydrogen.position);
      const mesh = new THREE.Mesh(sphere, hydrogenMaterial);
      mesh.position.copy(position);
      mesh.scale.setScalar(0.3);
      mesh.userData.atom = {
        id: index,
        element: 'H',
        hydrogens: 0,
        parent: hydrogen.parent,
      } satisfies PickedAtom;
      group.add(mesh);
      atomMeshes.push(mesh);
      addCylinder(parent, position, 0.035, hydrogenMaterial);
      if (labelHydrogens) atomLabel('H', position, true);
    });

    fitCamera(model.radius);
  };

  const setOrientation = (yaw: number, pitch: number, roll: number): void => {
    group.rotation.set(
      THREE.MathUtils.degToRad(pitch),
      THREE.MathUtils.degToRad(yaw),
      THREE.MathUtils.degToRad(roll),
      'YXZ',
    );
  };

  const tumble = (deltaSeconds: number): void => {
    tumbler.step(deltaSeconds, group.quaternion);
  };

  const resetTumble = (): void => {
    tumbler.reset();
  };

  const getOrientation = (): { yaw: number; pitch: number; roll: number } => {
    orientationEuler.setFromQuaternion(group.quaternion, 'YXZ');
    return {
      yaw: THREE.MathUtils.radToDeg(orientationEuler.y),
      pitch: THREE.MathUtils.radToDeg(orientationEuler.x),
      roll: THREE.MathUtils.radToDeg(orientationEuler.z),
    };
  };

  const setLabelsVisible = (visible: boolean): void => {
    labelRenderer.domElement.style.display = visible ? '' : 'none';
  };

  const onPick = (handler: AtomPickHandler): void => {
    pickHandler = handler;
  };

  renderer.domElement.addEventListener('pointerdown', (event) => {
    pointerDown.x = event.clientX;
    pointerDown.y = event.clientY;
  });

  renderer.domElement.addEventListener('pointerup', (event) => {
    if (
      Math.hypot(event.clientX - pointerDown.x, event.clientY - pointerDown.y) >
      5
    ) {
      return;
    }
    const rect = renderer.domElement.getBoundingClientRect();
    pointer.x = ((event.clientX - rect.left) / rect.width) * 2 - 1;
    pointer.y = -((event.clientY - rect.top) / rect.height) * 2 + 1;
    raycaster.setFromCamera(pointer, camera);
    group.updateWorldMatrix(true, true);
    const hit = raycaster.intersectObjects(atomMeshes, false)[0];
    if (!hit) return;
    const atom = hit.object.userData.atom as PickedAtom | undefined;
    if (atom && pickHandler) pickHandler(atom);
  });

  const resetCamera = (): void => {
    camera.position.copy(defaultPosition);
    controls.target.set(0, 0, 0);
    controls.update();
  };

  const render = (): void => {
    controls.update();
    renderer.render(scene, camera);
    labelRenderer.render(scene, camera);
  };

  const resize = (): void => {
    const width = host.clientWidth;
    const height = host.clientHeight;
    if (width === 0 || height === 0) return;
    renderer.setSize(width, height, false);
    labelRenderer.setSize(width, height);
    camera.aspect = width / height;
    camera.updateProjectionMatrix();
  };
  const observer = new ResizeObserver(resize);
  observer.observe(host);
  resize();

  const dispose = (): void => {
    observer.disconnect();
    clear();
    sphere.dispose();
    atomMaterials.forEach((material) => material.dispose());
    bondMaterial.dispose();
    aromaticMaterial.dispose();
    hydrogenMaterial.dispose();
    controls.dispose();
    renderer.dispose();
    renderer.domElement.remove();
    labelRenderer.domElement.remove();
  };

  return {
    show,
    setOrientation,
    getOrientation,
    tumble,
    resetTumble,
    setLabelsVisible,
    onPick,
    resetCamera,
    render,
    dispose,
  };
}
