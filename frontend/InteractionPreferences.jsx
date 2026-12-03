// Preferencias de lectura (texto grande, contraste alto, guía) guardadas solo en este navegador.
export const defaultPreferences = {largeText: false, highContrast: false, guided: true};

export function readPreferences() {
  try {
    const stored = JSON.parse(localStorage.getItem('gemelo-interface') || '{}');
    return Object.fromEntries(Object.entries(defaultPreferences).map(([key, value]) => [key, typeof stored?.[key] === 'boolean' ? stored[key] : value]));
  } catch {return {...defaultPreferences};}
}

export default function InteractionPreferences({value, change}) {
  return <details className="card interaction-preferences"><summary>Lectura y guía de uso</summary>
    <p>Adapta la interfaz a tu preferencia. Solo estas opciones se recuerdan en este navegador; no se guardan vídeos ni datos de entrenamiento aquí.</p>
    <div className="preference-options">{[['largeText', 'Texto más grande'], ['highContrast', 'Contraste alto'], ['guided', 'Mostrar guía paso a paso']].map(([key, label]) =>
      <label className="check" key={key}><input type="checkbox" checked={value[key]} onChange={event => change({...value, [key]: event.target.checked})}/>{label}</label>)}</div>
  </details>;
}
