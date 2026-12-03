# Política de modalidades, estados y datos

Versión 2 · Describe la implementación actual, no una garantía de exactitud ni seguridad deportiva.

## Modalidades: objetivo compartido y política de conflicto

| Fuente / salida | Función real | Estado compartido | Si falta o falla | Qué no se deduce |
|---|---|---|---|---|
| Vídeo lateral y selección de textura | Proponer trayectoria con OpenCV y permitir inspección | Token privado, fotograma, puntos e intervalos del vídeo | Parar si hay pérdida/ambigüedad; permitir corrección y marcas manuales | La correlación no identifica semánticamente una barra |
| Ratón, táctil y teclado | Marcar, corregir, navegar y confirmar | Mismo borrador React | Campos numéricos y flechas como alternativa al clic | Una coordenada elegida no verifica su exactitud |
| Texto o reconocimiento local de voz | Interpretar gramática limitada y preparar una acción revisable | Sesión y vídeo actuales; borrador, fotograma u objetivo/percepción | Mantener texto, rechazar contexto/índice inválido y conservar instrucción | No guarda, no certifica puntos y no infiere dolor, esfuerzo o validez |
| Percepción declarada respecto al objetivo | Aportar información subjetiva a la comparación de ritmo | Objetivo y percepción del borrador del vídeo | Si no se indica, comparar tiempos sin inventar percepción | No se mide esfuerzo a partir de esa categoría |
| Tiempos de fases | Duraciones calculadas con marcas originales del vídeo | Puntos fiables, intervalos coherentes y tiempo confirmado | Bloquear si falta tiempo/validez; pedir corrección | No separa una pausa que no se ha marcado |
| Texto y voz local de salida | Comunicar comparación, error o resultado | Mismo mensaje revisable | Mantener texto cuando falta voz local | La disponibilidad de una API no prueba calidad acústica |
| Preferencias y guía | Adaptar presentación y sugerir primer paso pendiente | Tres preferencias explícitas y estado del borrador | Usar memoria si falla almacenamiento; siempre permitir vista sin guía | No clasifica experiencia, emoción o capacidades de la persona |

La voz y el texto son **entradas alternativas** al mismo parser; por sí solas no constituyen fusión de información. La integración con visión consiste en que las órdenes actúan sobre el mismo contexto del vídeo. La comparación de ritmo combina tardíamente la duración visual con objetivo y percepción declarados. El diagrama de fusión refleja estas dos relaciones distintas.

Regla actual: media de duración de subida frente a objetivo positivo; margen ±20 %. Sin percepción, se invita a añadirla. Con discrepancia, se muestran ambas fuentes y se sugiere revisar extremos y tiempo original. No se sobrescribe una medida para acomodarla a la percepción. La regla no modifica carga/descanso y no está validada como evaluación de fatiga.

## Estados e invalidaciones

El diagrama de estados representa el flujo conceptual del borrador, no un enum único almacenado en el servidor. Se deriva de `video`, `points`, `intervals`, `analysis`, `dirty` y `reviewed`.

- Cargar/seleccionar fotograma no confirma puntos. Una imagen pendiente de carga bloquea su marcación.
- Pedir seguimiento solo crea propuestas. Incorporarlas requiere confirmación y conserva anotaciones previas, incluso oclusiones.
- Modificar anotaciones guardadas del borrador, referencia o fases invalida cálculo y revisión previos.
- Cambiar el objetivo/percepción del ritmo no cambia los puntos ni la medición de velocidad.
- Confirmar la revisión vuelve al formulario con una medición preparada; guardar la serie es otra acción.
- El resultado de una serie futura se enlaza antes de recalibrar, conservando la predicción previa.
- Navegar entre secciones conserva el borrador. Recargar pierde lo no guardado. Liberar/cambiar vídeo vacía su espacio de trabajo. Un lector que quede en el servidor tras una recarga puede mantenerse hasta su caducidad, no se afirma borrado inmediato.

## Fronteras de datos y conservación

| Dato | Ubicación / duración real | Exportación y límites |
|---|---|---|
| Preferencias de lectura | Almacenamiento del navegador: texto grande, contraste, guía | No contiene vídeo, historial ni percepción; se recuerda hasta cambiar/borrar datos del navegador |
| Borrador, puntos no guardados, objetivo y percepción | Memoria de la página, por sesión/modo y vídeo | No sobrevive a recarga; objetivo/percepción no se guardan en el JSON |
| Vídeo de trabajo de análisis | Archivo temporal del servidor; token por navegador/modo; caduca tras 30 minutos sin peticiones de vídeo, con barrido periódico | Se libera por acción/flujo normal o caducidad; un cierre abrupto puede dejar restos temporales |
| Historial | JSON local real/demo en la carpeta de datos configurada | Incluye perfil, series, decisiones y evidencia guardada; no hay cifrado o autenticación de aplicación |
| Vídeo conservado voluntariamente | Archivo local enlazado por huella a la serie | No va dentro del JSON exportado. No borrarlo sin comprobar qué serie lo referencia |
| Clip de profundidad opcional | Trabajo temporal en `data/runtime/depth-jobs`, procesado localmente | Se elimina al terminar normalmente. Revisar restos tras fallos o cierres forzados |
| Exportación | Descarga JSON local del modo elegido | Puede contener datos personales. Revisar/seudonimizar antes de compartir; «local» no significa «anónimo» |
| Informe S12 | Carpeta nueva de prueba con manifest, vídeo, informe y exportación sintéticos | No usarlo como prueba de usuarios ni precisión en atletas |

El servidor está previsto para localhost y un solo usuario local. La cookie de espacio de trabajo separa vídeos temporales; no es un sistema de autenticación. No se han habilitado servicios externos para procesar estos vídeos o reconocer voz remotamente. No se suben datos por el mero hecho de exportar un JSON: compartirlo posteriormente es otra acción.

## Verificación de accesibilidad pendiente

La implementación aporta etiquetas, foco visible, enlace de salto, teclado, texto mayor, contraste y preferencia de movimiento reducido. Falta registrar resultados de zoom/reflujo, orden de foco en móvil, lector de pantalla, contraste medido y uso real sin audio. No hay una certificación WCAG ni se afirma que todo usuario pueda completar la tarea.
