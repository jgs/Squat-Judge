import {cleanup, render, screen} from '@testing-library/react';
import {afterEach, expect, test, vi} from 'vitest';
import ErrorBoundary from './ErrorBoundary.jsx';
import {epley} from './App.jsx';

afterEach(cleanup);

test('un fallo de representación muestra una salida recuperable en lugar de una pantalla en blanco', () => {
  const silence = vi.spyOn(console, 'error').mockImplementation(() => {});
  const Broken = () => {throw new Error('fallo de prueba');};
  render(<ErrorBoundary><Broken/></ErrorBoundary>);
  expect(screen.getByRole('alert').textContent).toContain('El historial guardado no se ha modificado');
  expect(screen.getByRole('button', {name: 'Recargar la aplicación'})).toBeTruthy();
  silence.mockRestore();
});

test('Epley no infla una repetición única ni acepta entradas sin sentido', () => {
  expect(epley('100', '1')).toBe(100);
  expect(epley('100', '3')).toBeCloseTo(110);
  expect(epley('102,5', '2')).toBeCloseTo(109.333, 2);
  for (const [load, reps] of [['', '1'], ['100', ''], ['abc', '3'], ['100', '0'], ['100', '2,5'], ['-5', '3'], ['100', '31']]) expect(epley(load, reps)).toBeNull();
});
