# S05 · Especificación de casos de uso

Versión 2 · 22/10/2026. Alcance: comportamiento actual de Atleta / Barra. Actores: atleta y entrenador; cualquiera puede manejar la aplicación local para un solo atleta. El navegador y la API son componentes, no usuarios externos. El profesor es revisor del proyecto, no actor de la aplicación.

## CU01 · Preparar perfil y sesión

**Objetivo:** establecer el atleta, variante y contexto comparable antes de registrar series. **Entrada:** teclado, ratón o pantalla táctil. **Salida:** confirmación y sesión seleccionada. **Precondición:** servidor disponible y modo real o demo elegido.

1. La persona guarda nombre o alias y masa corporal en Resumen.
2. Abre Sesión actual e indica fecha, variante, contexto y notas.
3. Solicita crear la sesión. La API valida y escribe con la revisión vigente del historial.
4. La sesión aparece seleccionada y permite registrar una serie o cargar un vídeo.

**Alternativas:** masa o fecha no válidas → corregir el campo; falta de contexto → explicar qué falta; revisión obsoleta por otra pestaña → actualizar datos y revisar el borrador antes de reintentar. Cambiar de modo separa los datos reales y sintéticos. **Postcondición:** perfil/sesión persistidos únicamente en el modo elegido. **Aceptación:** al volver a consultar el historial aparece la sesión y se mantiene la variante/contexto.

## CU02 · Preparar acciones con texto o voz

**Objetivo:** reducir la entrada manual al preparar un borrador. **Precondición:** aplicación conectada; para modificar una serie, sesión seleccionada. **Entrada:** texto o reconocimiento local es-ES compatible. **Salida:** acción propuesta y borrador editable.

1. Abre Comandos por voz o texto.
2. Escribe «Prepara una serie de 60 kilos y 3 repeticiones» o activa voluntariamente la escucha local.
3. El sistema interpreta una instrucción admitida y muestra la acción propuesta.
4. La persona revisa y aplica la propuesta.
5. Se abre la sección correspondiente; puede corregir el borrador y guardar con el botón habitual.

**Alternativas:** instrucción no reconocida → mostrar ejemplos; voz local ausente o permiso denegado → mantener texto; paquete descargable → ofrecer descarga solo bajo acción explícita; cancelar escucha → abortar; cambio de sesión → cancelar el reconocimiento anterior. **Postcondición:** no se guarda una serie ni se acepta una recomendación automáticamente. **Aceptación:** la carga y repeticiones cambian tras Aplicar, sin una escritura de serie en la API.

**Ampliación de revisión contextual:** con un vídeo cargado, «Ve al fotograma 30» desplaza el visor y «Pon el objetivo de subida en 1,5 segundos» / «He sentido la subida rápida» preparan la comparación con sus fases visuales. Se revisan y aplican con el mismo botón. Un fotograma inexistente o la ausencia de vídeo produce un aviso y conserva la instrucción para corregirla. No se generan marcas fiables, cálculos ni guardados por voz. El objetivo/percepción del vídeo se mantienen en el borrador al navegar.

## CU03 · Capturar una repetición y consultar profundidad experimental (opcional)

**Objetivo:** obtener una sugerencia revisable de profundidad o una abstención explicada. **Precondición:** entornos y modelo local compatibles para inferencia; no requiere sesión. **Entrada:** vídeo o cámara sin audio. **Salida:** resultado visual y voz española local opcional.

1. Abre Evaluar sentadilla y carga un clip o abre la cámara.
2. Graba una repetición completa, termina la grabación y revisa el clip lateral.
3. Confirma atleta único, plano y visibilidad; selecciona un intervalo si hace falta.
4. Solicita evaluar; la API ejecuta el adaptador local.
5. El sistema muestra sugerencia de clase, incertidumbre o motivo de abstención; la persona puede grabar de nuevo.

**Alternativas:** permiso de cámara denegado → cargar archivo; clip demasiado grande o intervalo no apto → recortar/repetir; modelo ausente o contrato incompatible → abstención/error sin inventar clase; evaluación ya activa → esperar; voz ausente → leer texto. **Postcondición:** se libera cámara al terminar o salir; no se añade el clip al entrenamiento ni al historial de series. **Aceptación:** nunca se presenta el resultado experimental como certificación competitiva. Este caso no es necesario para la demo sintética S12.

## CU04 · Revisar vídeo y proponer trayectoria

**Objetivo:** obtener anotaciones de barra con menos trabajo manual. **Precondición:** sesión seleccionada y vídeo local apto para indexación. **Entrada:** archivo, clic, flechas o coordenadas. **Salida:** fotogramas, propuestas, parada y latencia de cálculo.

1. Carga un vídeo en Análisis de series; el servidor indexa tiempos reales y conserva orientación.
2. Espera la imagen y coloca la cruz en una textura contrastada de la barra.
3. Indica un final dentro de los límites: 240 transiciones y 10 segundos como máximo.
4. Solicita seguimiento; OpenCV devuelve puntos sin validar y motivo de parada.
5. Recorre las propuestas en el visor y decide incorporarlas tras comprobarlas o descartarlas.
6. Al incorporar, los puntos ya anotados prevalecen. Se invalida cualquier cálculo o revisión anterior del borrador.

**Alternativas:** falta de textura, borde, ambigüedad o salto excesivo → explicar el fallo y continuar con marcas manuales o desde otro punto; imagen no lista → bloquear marcas/seguimiento; clip caducado → recargar sin asumir validez; salir → cancelar petición del cliente; descartar → conservar anotaciones. El cálculo del servidor puede acabar después de cancelar el cliente. **Postcondición:** propuestas aisladas o anotaciones revisadas, sin escritura de series. **Aceptación:** una oclusión manual no se reemplaza por un punto automático fiable.

## CU05 · Delimitar fases y registrar velocidad revisada

**Objetivo:** transformar anotaciones revisadas en una medición con procedencia. **Precondición:** vídeo y puntos de barra; para m/s, referencia espacial y tiempo original confirmados. **Entrada:** selección de inicio, fondo/inicio de subida y final; longitud/procedencia de referencia. **Salida:** trayectoria, velocidad por repetición y calidad.

1. Selecciona los tres extremos de cada repetición y añade el intervalo.
2. Indica extremos de referencia, longitud y procedencia medida o ficha del modelo exacto.
3. Confirma cámara fija, mismo plano y tiempo original.
4. Solicita cálculo. La API valida orden, coherencia vertical, oclusiones y calibración.
5. Revisa resultados y confirma la revisión de todas las repeticiones.
6. Vuelve al formulario con la medición preparada; completa carga/esfuerzo/incidencias y pulsa Guardar serie.

**Alternativas:** escala supuesta → revisión en píxeles sin registro de m/s; intervalo incoherente, ausencia de puntos u oclusión → corregir; cambiar calibración o puntos → invalidar resultados previos; volver sin confirmar → conservar borrador sin medición preparada. **Postcondición:** serie guardada con evidencia y procedencia; el vídeo solo se conserva si se solicitó. Una medición consumida no se reutiliza en otra serie. **Aceptación:** sin referencia y revisión no se registra una velocidad de vídeo.

## CU06 · Contrastar ritmo, objetivo y percepción

**Objetivo:** dar una respuesta comprensible a la combinación de datos visuales y percepción declarada. **Precondición:** intervalos y puntos válidos, vídeo no marcado inválido y tiempo original confirmado. **Entrada:** objetivo de duración de subida y percepción respecto al objetivo. **Salida:** tiempos, coincidencia/discrepancia y síntesis local opcional.

1. Consulta bajada hasta inicio de subida, subida y duración total.
2. Elige su objetivo de subida y declara lenta, rápida o dentro del objetivo.
3. El sistema compara la media de subida con un margen de ±20 % respecto al objetivo.
4. Si las fuentes discrepan, lo explica y propone revisar los límites y el tiempo original.
5. La persona puede ajustar extremos/objetivo o mantener su percepción; puede escuchar el texto con una voz local española.

**Alternativas:** falta percepción → invitar a añadirla, sin inventarla; objetivo no positivo → solicitar corrección; vídeo/intervalo inválido → bloquear comparación; voz no disponible → conservar resultado escrito. **Postcondición:** no se prescribe carga, se infiere fatiga ni se cambia una medición para hacerla coincidir con la percepción. Objetivo y percepción permanecen en el borrador del vídeo al cambiar de sección, pero no se guardan en disco y se borran al recargar o liberar el vídeo. **Aceptación:** con subida de 1,5 s, objetivo 1 s y percepción rápida aparece una discrepancia visible.

## CU07 · Decidir y observar la siguiente serie

**Objetivo:** cerrar el bucle observa → asimila → predice → actúa con decisión humana. **Precondición:** una serie realizada y la recomendación/modelo de su sesión. **Entrada:** aceptar, modificar o rechazar; carga y descanso decididos; siguiente serie. **Salida:** decisión, predicción previa y resultado observado.

1. Consulta recomendación, motivos, versión del modelo y límites.
2. Selecciona Aceptar, Modificar o Rechazar; registra carga, descanso y motivo.
3. El sistema conserva la versión y predicción previas y prepara el siguiente borrador.
4. Registra lo realmente realizado en la siguiente serie de esa misma sesión.
5. Se enlaza el resultado a la decisión previa; el modelo se actualiza después.

**Alternativas:** dolor/incidencia o medición inválida → revisión humana sin ajuste automático; modelo cambiado → revisar antes de guardar; no registrar decisión antes de otra serie → no reconstruirla retrospectivamente; serie sin medida o con carga/descanso distintos → conservar resultado, sin usarlo como observación comparable de precisión. **Postcondición:** se mantiene separada la decisión de lo realmente aplicado. **Aceptación:** la serie futura no figura entre los datos de entrenamiento de su propia predicción.

## CU08 · Consultar historial y exportar

**Objetivo:** inspeccionar el ciclo y conservar un archivo local auditable. **Precondición:** modo seleccionado; puede no haber registros. **Entrada:** navegación y descarga local. **Salida:** series, decisiones, validación y JSON.

1. Abre Historial y validación.
2. Revisa decisiones, predicciones y resultados; distingue observaciones válidas de datos insuficientes.
3. Exporta JSON del modo seleccionado.
4. Comprueba que contiene la decisión y la siguiente serie vinculadas.

**Alternativas:** sin decisiones comparables → mostrar datos insuficientes; vídeo conservado ausente → informar y mantener evidencia; los vídeos no viajan dentro del JSON. La importación de un historial queda fuera del recorrido de demo y exige revisión/confirmación de sustitución según el flujo existente. **Postcondición:** exportación local sin cambiar el historial. **Aceptación:** los registros sintéticos permanecen identificados como tales y separados del modo real.

## CU09 · Adaptar lectura y guía

**Objetivo:** ajustar presentación y ayuda a una preferencia explícita. **Precondición:** aplicación abierta. **Entrada:** teclado, ratón o pantalla táctil. **Salida:** presentación adaptada y guía contextual.

1. Abre Lectura y guía de uso.
2. Activa/desactiva texto mayor, contraste alto y guía paso a paso.
3. La interfaz aplica la elección y recuerda únicamente esos tres valores booleanos en este navegador.
4. En Análisis de series, la guía muestra el primer paso pendiente y enlaza a sus controles disponibles.
5. La persona completa o corrige el paso; la guía refleja el nuevo estado del borrador.

**Alternativas:** almacenamiento bloqueado o corrupto → valores por defecto y adaptación en memoria; ausencia de vídeo → solo enlazar el paso de carga; preferencia de movimiento reducido del sistema → respetarla; tarea avanzada → desactivar guía sin cambiar los datos. **Postcondición:** no se guarda entrenamiento en el almacenamiento del navegador ni se infiere experiencia o capacidad. **Aceptación:** los ajustes de lectura sobreviven a volver a abrir la interfaz, mientras el objetivo/percepción del vídeo no sobrevive a una recarga. La guía no declara científicamente válido un vídeo por tener campos completados.
