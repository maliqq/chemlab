import { renameSync } from 'node:fs';
import { join } from 'node:path';
import { defineConfig } from 'vite';

/**
 * Standalone chemlab landing. It has relative asset URLs, so the built `index.html` can be served on its own.
 */
export default defineConfig({
  base: './',
  publicDir: false,
  plugins: [
    {
      name: 'rename-chemlab-landing',
      writeBundle(options) {
        const directory = options.dir ?? 'projects/chemlab/landing-dist';
        renameSync(join(directory, 'chemlab.html'), join(directory, 'index.html'));
      },
    },
  ],
  build: {
    outDir: 'projects/chemlab/landing-dist',
    emptyOutDir: true,
    rollupOptions: {
      input: { index: 'chemlab.html' },
      output: {
        entryFileNames: 'app.js',
        chunkFileNames: 'app-[name].js',
        assetFileNames: 'app.[ext]',
      },
    },
  },
});
