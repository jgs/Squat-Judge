// Regenera los SVG y PNG de docs/diseno/final/diagramas a partir de sus fuentes Mermaid (.mmd).
// Solo hace falta para editar los diagramas; leerlos no necesita nada. Requiere los paquetes «mermaid» y «playwright»:
//   node docs/diseno/render.mjs [ruta a mermaid.min.js]
import {readdirSync, readFileSync, writeFileSync} from 'node:fs';
import {createRequire} from 'node:module';
import {dirname, join} from 'node:path';
import {fileURLToPath} from 'node:url';

const require = createRequire(import.meta.url);
const folder = join(dirname(fileURLToPath(import.meta.url)), 'final', 'diagramas');
const library = process.argv[2] || require.resolve('mermaid/dist/mermaid.min.js');
const {chromium} = require('playwright');

const browser = await chromium.launch();
const page = await browser.newPage({viewport: {width: 2400, height: 1600}, deviceScaleFactor: 2});
await page.setContent('<!doctype html><html lang="es"><body style="margin:0;background:white"><div id="out" style="display:inline-block;padding:24px"></div></body></html>');
await page.addScriptTag({path: library});
for (const file of readdirSync(folder).filter(name => name.endsWith('.mmd')).sort()) {
  const source = readFileSync(join(folder, file), 'utf8');
  const svg = await page.evaluate(async code => {
    mermaid.initialize({startOnLoad: false, theme: 'neutral', htmlLabels: false, flowchart: {htmlLabels: false, useMaxWidth: false, wrappingWidth: 260},
      sequence: {useMaxWidth: false}, state: {useMaxWidth: false}, themeVariables: {fontFamily: 'Arial, sans-serif', fontSize: '16px'}});
    const {svg} = await mermaid.render('d' + Math.random().toString(36).slice(2), code);
    document.getElementById('out').innerHTML = svg;
    return svg;
  }, source);
  const name = file.replace(/\.mmd$/, '');
  writeFileSync(join(folder, `${name}.svg`), svg);
  await page.locator('#out').screenshot({path: join(folder, `${name}.png`)});
  console.log(name);
}
await browser.close();
