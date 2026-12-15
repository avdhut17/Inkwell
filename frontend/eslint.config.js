// ESLint flat config (replaces the legacy .eslintrc.cjs, ignored by ESLint >= 9).
import js from '@eslint/js';
import globals from 'globals';
import tseslint from '@typescript-eslint/eslint-plugin';
import tsParser from '@typescript-eslint/parser';
import svelte from 'eslint-plugin-svelte';
import prettier from 'eslint-config-prettier';

export default [
  {
    ignores: [
      'build/**',
      '.svelte-kit/**',
      'node_modules/**',
      'coverage/**',
      'playwright-report/**',
      'test-results/**',
    ],
  },
  js.configs.recommended,
  ...tseslint.configs['flat/recommended'],
  ...svelte.configs['flat/recommended'],
  {
    // App code runs in both browser (Svelte) and Node (server.js, config
    // files, tests); the old .eslintrc declared browser+node+es2022 envs.
    files: ['**/*.{js,mjs,ts,svelte}'],
    languageOptions: {
      globals: { ...globals.browser, ...globals.node },
    },
  },
  {
    // Tests and ambient declarations use `any` pragmatically for mocks.
    files: ['tests/**', '**/*.d.ts'],
    rules: {
      '@typescript-eslint/no-explicit-any': 'warn',
    },
  },
  {
    files: ['**/*.svelte'],
    languageOptions: {
      parserOptions: {
        parser: tsParser,
      },
    },
    rules: {
      // Intentional: {@html} is only fed escapeHtml() output.
      'svelte/no-at-html-tags': 'off',
      'svelte/no-at-html': 'off',
    },
  },
  {
    rules: {
      'no-unused-vars': 'warn',
      '@typescript-eslint/no-unused-vars': 'warn',
    },
  },
  prettier,
];
