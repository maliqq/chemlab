import * as THREE from 'three';

/**
 * Free rigid-body rotation around the intermediate principal axis.
 *
 * The asymmetric inertia tensor (I1 < I2 < I3) makes rotation about the middle
 * axis unstable: the body periodically flips without any external torque. This
 * is the Dzhanibekov / tennis-racket effect used by the catalog motion.
 */
export type Tumbler = {
  reset: () => void;
  step: (deltaSeconds: number, quaternion: THREE.Quaternion) => void;
  omega: () => THREE.Vector3;
};

const INERTIA = new THREE.Vector3(1, 1.35, 2);
const INITIAL_OMEGA = new THREE.Vector3(0.4, 2.0, 0.08);

export function createTumbler(): Tumbler {
  const omega = INITIAL_OMEGA.clone();
  const delta = new THREE.Quaternion();
  const axis = new THREE.Vector3();

  const reset = (): void => {
    omega.copy(INITIAL_OMEGA);
  };

  const step = (deltaSeconds: number, quaternion: THREE.Quaternion): void => {
    const dt = Math.min(Math.max(deltaSeconds, 0), 0.05);
    if (dt === 0) return;
    const w1 = omega.x;
    const w2 = omega.y;
    const w3 = omega.z;
    omega.x += ((INERTIA.y - INERTIA.z) / INERTIA.x) * w2 * w3 * dt;
    omega.y += ((INERTIA.z - INERTIA.x) / INERTIA.y) * w3 * w1 * dt;
    omega.z += ((INERTIA.x - INERTIA.y) / INERTIA.z) * w1 * w2 * dt;

    const speed = omega.length();
    if (speed < 1e-9) return;
    axis.copy(omega).normalize();
    delta.setFromAxisAngle(axis, speed * dt);
    quaternion.multiply(delta).normalize();
  };

  return { reset, step, omega: () => omega.clone() };
}
