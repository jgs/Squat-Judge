import {render, screen} from '@testing-library/react';
import {describe, expect, it} from 'vitest';
import {BottomSnapshot} from './BottomSnapshot.jsx';

describe('Captura del punto más bajo', () => {
  it('muestra la imagen con su instante y permite guardarla, sin presentarla como prueba de validez', () => {
    render(<BottomSnapshot src="data:image/jpeg;base64,AAAA" seconds={1.5} fileName="fondo.jpg"/>);
    expect(screen.getByRole('img', {name: 'Captura del punto más bajo observado (1,5 s)'})).toBeTruthy();
    expect(screen.getByRole('link', {name: 'Guardar captura'}).getAttribute('download')).toBe('fondo.jpg');
    expect(screen.getByText(/no demuestra por sí sola/)).toBeTruthy();
  });
  it('no pinta nada mientras no hay imagen', () => {
    const {container} = render(<BottomSnapshot src=""/>);
    expect(container.innerHTML).toBe('');
  });
});
