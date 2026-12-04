import js from '@eslint/js';
import globals from 'globals';
import hooks from 'eslint-plugin-react-hooks';

export default [
  { ignores: ['dist/**', 'node_modules/**', '.venv/**', 'data/**', 'output/**'] },
  js.configs.recommended,
  { files: ['frontend/**/*.{js,jsx}'], languageOptions: { globals: {...globals.browser, ...globals.es2021}, parserOptions: { ecmaFeatures: { jsx: true } } },
    plugins: {'react-hooks': hooks}, rules: { 'no-unused-vars': ['error', {varsIgnorePattern: '^[A-Z_]', argsIgnorePattern: '^_'}],
      'react-hooks/rules-of-hooks': 'error', 'react-hooks/exhaustive-deps': 'error' } },
];
