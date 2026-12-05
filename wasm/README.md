# WASM kernel

Scalar mirror of the reference force field and integrator:

- `coulomb_energy`, `coulomb_force`, `bond_energy`
- `coulomb_energy_batch(n, charges*, coordinates*, softness)`
- `harmonic_verlet_energy(x0, v0, k, mass, dt, steps)`

The graph contract stays in `core/molecule.py`; JS/TS may pass flat typed arrays
to the batch entry point. Build and test:

```sh
cd wasm
cargo test
cargo build --release --target wasm32-unknown-unknown
```

CI runs both commands with the `wasm32-unknown-unknown` target.
