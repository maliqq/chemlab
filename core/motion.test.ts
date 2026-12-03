import { describe, expect, test } from 'bun:test';
import * as THREE from 'three';
import { createTumbler } from '../src/chemlab3d/motion';

describe('Dzhanibekov tumbler', () => {
  test('integrates a unit quaternion and flips the intermediate axis', () => {
    const tumbler = createTumbler();
    const quaternion = new THREE.Quaternion();
    let previous = tumbler.omega().y;
    let flips = 0;
    for (let step = 0; step < 600; step += 1) {
      tumbler.step(1 / 60, quaternion);
      const current = tumbler.omega().y;
      if (current * previous < 0) flips += 1;
      previous = current;
    }
    expect(quaternion.length()).toBeCloseTo(1, 8);
    expect(quaternion.equals(new THREE.Quaternion())).toBe(false);
    expect(flips).toBeGreaterThan(0);
  });

  test('reset restores the initial angular velocity', () => {
    const tumbler = createTumbler();
    const quaternion = new THREE.Quaternion();
    tumbler.step(0.2, quaternion);
    tumbler.reset();
    expect(tumbler.omega().y).toBe(2);
  });
});
