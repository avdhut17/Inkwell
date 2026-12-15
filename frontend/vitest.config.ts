import { defineConfig } from 'vitest/config';
import { svelte, vitePreprocess } from '@sveltejs/vite-plugin-svelte';
import { svelteTesting } from '@testing-library/svelte/vite';
import path from 'path';
import { fileURLToPath } from 'url';

const __dirname = path.dirname(fileURLToPath(import.meta.url));

export default defineConfig({
  plugins: [
    svelte({
      configFile: false,
      compilerOptions: { dev: false },
      emitCss: false,
      preprocess: vitePreprocess(),
    }),
    // Adds the 'browser' resolve condition Svelte 5 needs under vitest.
    svelteTesting(),
  ],
  test: {
    environment: 'jsdom',
    globals: true,
    setupFiles: ['./tests/setup.ts'],
    include: ['tests/unit/**/*.test.ts'],
    coverage: {
      provider: 'v8',
      reporter: ['text', 'json', 'html'],
      exclude: ['node_modules/', 'tests/', '**/*.d.ts', '**/*.config.*'],
      thresholds: {
        lines: 80,
        functions: 80,
        branches: 70,
        statements: 80,
      },
    },
    typecheck: {
      tsconfig: false,
    },
    server: {
      deps: {
        inline: ['svelte'],
      },
    },
  },
  resolve: {
    alias: {
      $lib: path.resolve(__dirname, 'src/lib'),
    },
  },
  // Vite 8's OXC transformer chokes on SvelteKit's "$app/tsconfig" extends
  // alias outside a Kit build; esbuild handles the test files fine.
  oxc: false,
  esbuild: {
    target: 'es2022',
  },
});
