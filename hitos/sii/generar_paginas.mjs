// Convierte las fuentes revisadas del dossier en páginas HTML para lectura sin conexión.
// Uso: node hitos/sii/generar_paginas.mjs [ruta al módulo ESM de marked]
import {readFile, writeFile} from 'node:fs/promises';
import {dirname, isAbsolute, resolve} from 'node:path';
import {fileURLToPath, pathToFileURL} from 'node:url';

const root = dirname(fileURLToPath(import.meta.url));
const provided = process.argv[2];
const moduleName = provided ? pathToFileURL(isAbsolute(provided) ? provided : resolve(provided)).href : 'marked';
const {marked} = await import(moduleName);
const sources = ['README', '02-casos-de-uso', '04-esqueleto', '05-demostracion', '06-requisitos', '07-evaluacion', '08-interaccion-datos', '09-entrega-revisiones'];
const outputs = new Map(sources.map(name => [name+'.md', name === 'README' ? 'trazabilidad.html' : name+'.html']));
const css = `*{box-sizing:border-box}body{font:17px/1.7 system-ui,sans-serif;max-width:1080px;margin:auto;padding:36px 28px;color:#24343e;background:#f5f5f2}main{background:white;border:1px solid #d4dbdc;border-radius:7px;padding:32px}h1{font-size:34px;line-height:1.25}h2{font-size:24px;border-top:1px solid #d4dbdc;margin-top:32px;padding-top:20px}h3{font-size:20px}a{color:#28536b}pre{background:#eef2f3;padding:20px;white-space:pre-wrap;overflow-wrap:anywhere}code{font:14px/1.6 ui-monospace,monospace}p code,td code,li code{background:#eef2f3;padding:2px 4px}table{width:100%;border-collapse:collapse;font-size:14px;display:block;overflow:auto}th,td{padding:12px;border:1px solid #d4dbdc;vertical-align:top;text-align:left}th{background:#edf1f2}footer{font-size:14px;margin-top:25px}@media(max-width:600px){body{padding:15px}main{padding:20px}h1{font-size:28px}}@media print{body{padding:0;background:white;max-width:none;font-size:11px}main{border:0;padding:0}h1{font-size:24px}h2{font-size:18px;break-after:avoid}p,li{orphans:3;widows:3}table{display:table;overflow:visible;font-size:10px}tr{break-inside:avoid}pre{break-inside:avoid}nav,footer{display:none}a{color:inherit}}`;
for (const [sourceName, outputName] of outputs) {
  let source = await readFile(resolve(root, sourceName), 'utf8');
  for (const [input, output] of outputs) source = source.replaceAll(']('+input+')', ']('+output+')');
  const title = source.split('\n')[0].replace(/^#\s*/, '');
  const content = marked.parse(source).replaceAll('<img ', '<img style="max-width:100%;height:auto" ');
  await writeFile(resolve(root, outputName), `<!doctype html><html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>${title}</title><style>${css}</style></head><body><nav><a href="index.html">← Dossier de hitos</a></nav><main>${content}</main><footer>Fuente editable: <a href="${sourceName}">${sourceName}</a> · Versión documental del 22/10/2026</footer></body></html>`, 'utf8');
}
