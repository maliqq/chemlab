import { renameSync } from 'node:fs';
import { join } from 'node:path';
import { defineConfig } from 'vite';

/**
 * Standalone chemlab 3D catalog. It imports the generated `catalog-data.json`
 * and ships its own HTML entry, so it can be copied next to the landing.
 */
export default defineConfig({
  base: './',
  publicDir: false,
  plugins: [
    {
      name: 'rename-chemlab-catalog',
      writeBundle(options) {
        const directory = options.dir ?? 'projects/chemlab/catalog-dist';
        renameSync(
          join(directory, 'chemlab3d.html'),
          join(directory, 'index.html'),
        );
      },
    },
  ],
  build: {
    outDir: 'projects/chemlab/catalog-dist',
    emptyOutDir: true,
    rollupOptions: {
      input: { index: 'chemlab3d.html' },
      output: {
        entryFileNames: 'app.js',
        chunkFileNames: 'app-[name].js',
        assetFileNames: 'app.[ext]',
      },
    },
  },
});
