default: test

# Python data layers, page generators and the Three.js layout.
test:
    bun run test

typecheck:
    bun run typecheck

# Build the deployable static tree at public/.
build:
    bun run build

format:
    bun run format

clean:
    rm -rf node_modules public core/landing-dist core/table-dist core/catalog-dist core/reactions-dist core/catalog-data.json core/semiconductors-dist core/orbits-dist
