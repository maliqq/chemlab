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
    rm -rf node_modules public projects/chemlab/landing-dist projects/chemlab/table-dist projects/chemlab/catalog-dist projects/chemlab/reactions-dist projects/chemlab/catalog-data.json
