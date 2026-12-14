import js from '@eslint/js'
import globals from 'globals'
import reactHooks from 'eslint-plugin-react-hooks'
import reactRefresh from 'eslint-plugin-react-refresh'
import { defineConfig, globalIgnores } from 'eslint/config'

export default defineConfig([
  globalIgnores(['dist']),
  {
    files: ['**/*.{js,jsx}'],
    extends: [
      js.configs.recommended,
      reactHooks.configs.flat.recommended,
      reactRefresh.configs.vite,
    ],
    languageOptions: {
      ecmaVersion: 2020,
      // __APP_VERSION__ la inyecta Vite al compilar (vite.config.js)
      globals: { ...globals.browser, __APP_VERSION__: 'readonly' },
      parserOptions: {
        ecmaVersion: 'latest',
        ecmaFeatures: { jsx: true },
        sourceType: 'module',
      },
    },
    rules: {
      'no-unused-vars': ['error', { varsIgnorePattern: '^[A-Z_]' }],
      // Cada contexto exporta su proveedor y su hook en el mismo archivo
      'react-refresh/only-export-components': ['error', { allowExportNames: ['useAuth', 'useTeam'] }],
    },
  },
  {
    // Plantilla del service worker: Vite sustituye __VERSION__ y __FICHEROS__ al compilar
    files: ['src/sw.plantilla.js'],
    languageOptions: { globals: { ...globals.serviceworker, __FICHEROS__: 'readonly' } },
  },
  {
    // Ficheros de configuración: se ejecutan en Node
    files: ['*.config.js', 'scripts/**/*.mjs'],
    languageOptions: { globals: globals.node },
  },
])
