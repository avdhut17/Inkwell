const tsParser = require('@typescript-eslint/parser');

module.exports = {
  root: true,
  env: {
    browser: true,
    es2022: true,
    node: true,
  },
  extends: ['eslint:recommended', 'plugin:svelte/recommended'],
  parser: 'svelte-eslint-parser',
  parserOptions: {
    parser: tsParser,
    ecmaVersion: 2022,
    sourceType: 'module',
  },
  plugins: ['svelte'],
  ignorePatterns: ['build/**', '.svelte-kit/**', 'node_modules/**'],
  rules: {
    'no-unused-vars': 'warn',
    'svelte/no-at-html': 'off', // we intentionally use {@html} with escapeHtml
    'svelte/no-at-html-tags': 'off', // we intentionally use {@html} with escapeHtml
  },
  overrides: [
    {
      files: ['*.svelte'],
      parser: 'svelte-eslint-parser',
      parserOptions: {
        parser: tsParser,
      },
    },
  ],
};
