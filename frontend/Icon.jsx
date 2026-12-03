// Iconos del menú dibujados como trazos SVG, sin dependencias externas.
const paths = {
  overview: ['M3 3h7v7H3z', 'M14 3h7v7h-7z', 'M3 14h7v7H3z', 'M14 14h7v7h-7z'],
  video: ['M3 5h13v14H3z', 'm16 10 5-3v10l-5-3', 'm8 9 4 3-4 3z'],
  session: ['M7 3v4m10-4v4', 'M4 5h16v16H4z', 'M4 11h16', 'm8 16 2 2 5-4'],
  analysis: ['M4 3v17h17', 'm7 14 4-5 4 3 5-7'],
  model: ['M12 3 3 8l9 5 9-5-9-5z', 'm3 12 9 5 9-5', 'm3 16 9 5 9-5'],
  scenario: ['M4 7h16M4 17h16', 'M8 4v6m8 4v6'],
  history: ['M3 11a9 9 0 1 1 2 7', 'M3 4v7h7', 'M12 7v5l3 2'],
  upload: ['M12 16V3', 'm7 8 5-5 5 5', 'M4 15v6h16v-6'],
  camera: ['M3 7h4l2-3h6l2 3h4v14H3z', 'M16 13a4 4 0 1 1-8 0 4 4 0 0 1 8 0'],
  check: ['m5 12 4 4L19 6'],
  arrow: ['M4 12h16', 'm14 6 6 6-6 6'],
  shield: ['m12 3 8 3v6c0 5-8 9-8 9s-8-4-8-9V6l8-3z', 'm8 12 3 3 5-6'],
};

export default function Icon({name, size = 20, ...props}) {
  return <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.65" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true" focusable="false" {...props}>{(paths[name] || paths.overview).map((d, i) => <path key={i} d={d}/>)}</svg>;
}
