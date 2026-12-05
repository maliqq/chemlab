//! Scalar kernel shared with the planned WASM hot loop.
//!
//! The functions take SI scalars and flat arrays so a JS/TS caller can pass
//! typed-array views without a JSON parser in the hot path. The Python
//! `core/molecule.py` contract stays the source of truth for the graph; this
//! crate only mirrors the force-field and integrator formulas from
//! `core/forcefield.py` and `core/integrator.py`.

pub const COULOMB: f64 = 8.987_551_792_3e9;

/// Soft-core Coulomb energy in joules.
#[no_mangle]
pub extern "C" fn coulomb_energy(q1: f64, q2: f64, radius: f64, softness: f64) -> f64 {
    if radius < 0.0 || softness <= 0.0 {
        return f64::NAN;
    }
    COULOMB * q1 * q2 / (radius * radius + softness * softness).sqrt()
}

/// Radial Coulomb force `F_r` in newtons (positive is repulsive).
#[no_mangle]
pub extern "C" fn coulomb_force(q1: f64, q2: f64, radius: f64, softness: f64) -> f64 {
    if radius < 0.0 || softness <= 0.0 {
        return f64::NAN;
    }
    let denominator = (radius * radius + softness * softness).powf(1.5);
    COULOMB * q1 * q2 * radius / denominator
}

/// Harmonic bond energy in joules.
#[no_mangle]
pub extern "C" fn bond_energy(radius: f64, rest: f64, k: f64) -> f64 {
    0.5 * k * (radius - rest) * (radius - rest)
}

/// Total Coulomb energy for `n` particles from flat arrays.
///
/// `charges` has `n` elements; `coordinates` has `3*n` elements in x, y, z
/// order. Returns NaN for malformed input.
#[no_mangle]
pub unsafe extern "C" fn coulomb_energy_batch(
    n: usize,
    charges: *const f64,
    coordinates: *const f64,
    softness: f64,
) -> f64 {
    if n == 0 || charges.is_null() || coordinates.is_null() || softness <= 0.0 {
        return f64::NAN;
    }
    let charges = std::slice::from_raw_parts(charges, n);
    let coords = std::slice::from_raw_parts(coordinates, 3 * n);
    let mut total = 0.0;
    for i in 0..n {
        for j in (i + 1)..n {
            let dx = coords[3 * j] - coords[3 * i];
            let dy = coords[3 * j + 1] - coords[3 * i + 1];
            let dz = coords[3 * j + 2] - coords[3 * i + 2];
            total += coulomb_energy(charges[i], charges[j], (dx * dx + dy * dy + dz * dz).sqrt(), softness);
        }
    }
    total
}

/// Energy of a 1D harmonic oscillator at time `t` after `steps` velocity-Verlet steps.
#[no_mangle]
pub extern "C" fn harmonic_verlet_energy(
    x0: f64,
    v0: f64,
    k: f64,
    mass: f64,
    dt: f64,
    steps: u32,
) -> f64 {
    if mass <= 0.0 || dt <= 0.0 {
        return f64::NAN;
    }
    let mut x = x0;
    let mut v = v0;
    let mut a = -k * x / mass;
    for _ in 0..steps {
        let half = v + 0.5 * a * dt;
        x += half * dt;
        a = -k * x / mass;
        v = half + 0.5 * a * dt;
    }
    0.5 * mass * v * v + 0.5 * k * x * x
}

#[cfg(test)]
mod tests {
    use super::*;

    fn close(a: f64, b: f64, tolerance: f64) -> bool {
        (a - b).abs() <= tolerance
    }

    #[test]
    fn coulomb_matches_the_reference() {
        let q = 1.602_176_634e-19;
        let energy = coulomb_energy(q, -q, 1.0e-10, 1.0e-12);
        assert!(close(energy, -2.307e-18, 1e-21));
        let force = coulomb_force(q, -q, 1.0e-10, 1.0e-12);
        assert!(force < 0.0);
    }

    #[test]
    fn soft_core_is_finite_at_zero() {
        let q = 1.602_176_634e-19;
        assert!(coulomb_energy(q, q, 0.0, 1e-12).is_finite());
        assert!(coulomb_force(q, q, 0.0, 1e-12).is_finite());
    }

    #[test]
    fn bond_energy_has_its_minimum_at_rest() {
        assert_eq!(bond_energy(1.5e-10, 1.5e-10, 100.0), 0.0);
        assert!(bond_energy(1.6e-10, 1.5e-10, 100.0) > 0.0);
    }

    #[test]
    fn harmonic_verlet_conserves_energy() {
        let initial = 0.5 * 1.0;
        let final_energy = harmonic_verlet_energy(1.0, 0.0, 1.0, 1.0, 0.01, 100_000);
        assert!(close(final_energy, initial, 1e-5));
    }

    #[test]
    fn batch_coulomb_matches_pairs() {
        let q = 1.602_176_634e-19;
        let charges = [q, -q];
        let coords = [0.0, 0.0, 0.0, 2.4e-10, 0.0, 0.0];
        let energy = unsafe { coulomb_energy_batch(2, charges.as_ptr(), coords.as_ptr(), 1e-12) };
        assert!(close(energy, coulomb_energy(q, -q, 2.4e-10, 1e-12), 1e-30));
    }
}
