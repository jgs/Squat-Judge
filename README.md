# Gemelo digital del sistema atleta–barra en sentadilla

Prototipo funcional local en castellano para ayudar a un atleta o entrenador a elegir la carga y el descanso de la siguiente serie. Interfaz **React**, API **FastAPI** y motor interpretable Python/OpenCV. La decisión final es humana. No es una herramienta médica y no garantiza seguridad ni prevención de lesiones.

## Instalación y ejecución

Python 3.11 o superior y Node.js 22.12 o superior (verificado con Python 3.11 y Node.js 24). Desde la carpeta del proyecto, en PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
npm ci
npm run build
python app.py
```

Abra `http://127.0.0.1:8000`. FastAPI sirve la interfaz compilada y la API en un solo servidor. Reinicie Python después de la primera compilación o al cambiar el servidor. Las instalaciones iniciales descargan dependencias de los registros habituales; la ejecución del gemelo funciona localmente, sin servicios de pago ni una API de IA. No necesita Streamlit, YOLO, TensorFlow, Ollama o micrófono. La herramienta opcional de postura necesita `ultralytics` y el archivo local `yolov8n-pose.pt`; el servidor no descarga modelos automáticamente.

Para desarrollo con recarga de React, use dos terminales:

```powershell
# Terminal 1
python -m uvicorn server:app --host 127.0.0.1 --port 8000
# Terminal 2
npm run dev
```

Abra `http://127.0.0.1:5173`; Vite redirige `/api` al servidor local. El comando de compilación carga la configuración de forma nativa para evitar un problema de creación de procesos observado en Windows. No requiere modificar permisos del equipo.

El servidor debe permanecer ligado a `127.0.0.1`, con **un solo proceso trabajador**. Es una aplicación para un atleta y un usuario local; varias pestañas pueden consultar el mismo historial. No tiene autenticación ni cifrado de archivos y no debe exponerse a Internet. La API rechaza orígenes y nombres de host externos y usa una cookie de trabajo HttpOnly/SameSite para separar los vídeos temporales por navegador; esa cookie no constituye autenticación. Las escrituras se serializan y exigen una revisión del historial: una pestaña obsoleta recibe un aviso y conserva su borrador. Para otro atleta use otra carpeta de datos mediante `GEMELO_DATA_DIR`. No ejecute la versión histórica de Streamlit contra los mismos datos a la vez: sus escrituras no participan en este control.

## Inspección y reutilización de la aplicación

La copia local usaba Streamlit, OpenCV, NumPy, YOLOv8, TensorFlow/LSTM y Ollama. Disponía de análisis experimental de postura/profundidad, proporciones anatómicas, ranking OpenPowerlifting y una demostración de cámara con voz. No había AGENTS.md, archivo de dependencias ni pruebas en la aplicación principal. El remoto local es `Gosankyo/Squat-AI-Elite-Referee`; el enlace facilitado `jgs/Squat-Judge` no coincide con él y no pudo consultarse. Se trabajó sobre la copia local.

Se conservan el motor Python, OpenCV, los contratos del historial JSON, las reglas, las pruebas de cálculo y la estética de métricas, navegación lateral y acento rojo. Las seis secciones funcionan ahora en React, con FastAPI para persistencia y medición. El visor coloca las marcas en el navegador: mover la cruz no ejecuta Python ni vuelve a solicitar el fotograma. La visualización opcional de postura y la referencia competitiva permanecen en Resumen. Los modelos y cuadernos de investigación permanecen intactos. La carpeta preexistente `NLP_portfolio_fandi-o_anxo/` no se ha modificado.

`legacy/app_original.py` y `legacy/README_original.md` conservan la aplicación original. `legacy/app_streamlit.py` conserva el gemelo completo de la fase anterior, incluida la optimización del vídeo. El punto de entrada principal `app.py` arranca FastAPI; Streamlit ya no es dependencia de ejecución. Para consultar la versión histórica, cierre primero el servidor actual, instale `requirements-legacy.txt` y ejecute `python -m streamlit run legacy/app_streamlit.py --server.address 127.0.0.1 --browser.gatherUsageStats false`. Los historiales anteriores en `data/real.json` y `data/demo.json` se leen sin conversión ni reemplazo; no hace falta importar ni generar de nuevo sus datos.

El clasificador de profundidad y las proporciones de hombros no son una medición fiable de la barra. Por ese motivo no se usan para generar velocidades, ajustes de carga o garantías de seguridad. El entrenador LLM anterior no forma parte del gemelo. `demo_live.py` conserva la demostración experimental de cámara con inicio manual local y mensajes en castellano; necesita las dependencias anteriores. `voice_trigger.py` exige `allow_external=True` antes de enviar audio a Google y está desactivado por defecto.

## Flujo completo: observa → asimila → predice → actúa

1. En **Resumen**, guarde el nombre o alias y la masa corporal del atleta.
2. En **Sesión actual**, cree una sesión con fecha, variante, notas y grupo de técnica/equipamiento comparable. Cree series planificadas o registre directamente una realizada. Una serie realizada puede enlazarse a una planificación.
3. Registre carga, repeticiones, descanso realmente aplicado **antes** de la serie, RPE opcional (percepción de esfuerzo de 1 a 10), RIR opcional (repeticiones en reserva declaradas), dolor e incidencias. Puede adjuntar un vídeo y elegir conservarlo localmente.
4. Introduzca velocidades medidas por un dispositivo independiente identificando dispositivo/protocolo, o pulse **Analizar el vídeo de esta serie** dentro del formulario: conserva carga, descanso, esfuerzo, notas e incidencias y traslada el vídeo adjunto al análisis. Después de revisar, **Confirmar revisión y registrar serie** vuelve al formulario con procedencia y repeticiones preparadas. Pulse **Guardar serie** para conservarla y ver su recomendación. Use punto y coma para separar las velocidades de dispositivo y coma decimal: `0,60;0,56;0,52`. Las series sin medición son registros del usuario y no calibran velocidad.
5. **Gemelo digital** muestra referencias por carga, modelo actual, su versión e indicadores de fatiga. **Simulación de escenarios** compara cambios de 0, ±2,5 y ±5 kg y descansos de 120/240 segundos.
6. Revise la recomendación y sus motivos. Registre **Aceptar**, **Modificar** o **Rechazar**, junto con la carga y el descanso que ha decidido aplicar. Rechazar una recomendación también permite guardar su propia decisión. La predicción utiliza la carga decidida y conserva la versión previa del modelo.
7. La decisión humana rellena carga y descanso de la siguiente serie, que siguen siendo editables para registrar lo realmente aplicado. Registre la siguiente serie realizada de esa misma sesión. Se enlaza automáticamente a la decisión de la serie inmediatamente anterior. Se guardan por separado carga/descanso decididos, realmente aplicados y resultado observado. Después se actualiza el modelo. Cada nueva serie empieza sin medición, dolor ni incidencias preseleccionados: revise y registre esos datos de nuevo.
8. Consulte **Historial y validación** y exporte JSON. Se conserva la decisión aunque el resultado sea inválido o carezca de medición; ese resultado no cuenta para medir precisión.

Las series planificadas no cierran decisiones. Una decisión nunca se enlaza a otra sesión. Si omite registrar una decisión antes de la siguiente serie, no se reconstruye una predicción retroactiva.

El borrador de cada serie se conserva al cambiar entre las seis secciones, también desde la navegación lateral. El botón **Analizar el vídeo de esta serie** abre directamente el visor y **Confirmar revisión y registrar serie** vuelve al formulario. Cada sesión y modo tiene su propio borrador. Los borradores y anotaciones aún sin guardar viven en la memoria de la página: guarde antes de recargar o cerrar el navegador. Cambiar de sesión o de modo libera el vídeo de trabajo; si vuelve, deberá cargarlo de nuevo para medir. Las series guardadas permanecen en disco.

## Medición de vídeo y calibración

El flujo implementado es **anotación manual asistida**, no seguimiento automático. En **Análisis de series**:

1. Seleccione una sesión y cargue un vídeo lateral (máximo 100 MB y 18.000 fotogramas). Use cámara fija, barra visible y referencia vertical conocida en el mismo plano de movimiento. No use una anchura de hombros supuesta.
2. Elija fotogramas con el deslizador o los botones anterior/siguiente y marque el centro de la barra **con un clic sobre la imagen**. Espere a que termine de cargar: el visor bloquea la marcación durante la carga o si falla la imagen para no asociar un punto al fotograma anterior. La cruz se sitúa en las coordenadas originales, incluso si la imagen se muestra escalada. Puede afinar con flechas (1 píxel), Mayús + flechas (10 píxeles) e Intro para guardar un punto de barra, o con los campos X/Y. Confirme con Guardar o corregir punto. Las coordenadas corresponden a la imagen original; Y aumenta hacia abajo.
3. En un fotograma, seleccione Referencia: extremo superior o inferior y marque cada extremo con un clic, o introduzca sus coordenadas Y. Indique la longitud en metros y su procedencia: medida directamente o ficha del fabricante del modelo exacto. Registre objeto y medida, o marca, modelo, peso y fuente de la ficha. Confirme longitud, cámara fija, mismo plano y tiempo original sin cámara lenta ni aceleración. Se aplica al pulsar **Calcular y revisar resultados**. El sistema requiere al menos 10 píxeles de referencia. Una escala supuesta permite revisar puntos en píxeles, pero bloquea el cálculo y registro en m/s.
4. Por repetición, anote inicio de bajada, fondo/inicio de subida y final de subida. Añada puntos intermedios para revisar la trayectoria y marcar oclusiones. Defina los intervalos en orden. Los intervalos solapados, fases invertidas o puntos no fiables se rechazan o invalidan.
5. Revise trayectoria, velocidades y pérdida por repetición. Pulse **Confirmar revisión y registrar serie** para volver con la medición preparada. También puede **Volver al registro de la serie** sin confirmar. No necesita volver a cargar el vídeo para adjuntarlo: marque su conservación local al guardar. Para calibrar una serie deben estar medidas todas sus repeticiones; no se omiten oclusiones para aparentar una serie válida. Una vez registrada, esa anotación queda consumida en el espacio de trabajo; cargue el vídeo de la siguiente serie.

El vídeo se indexa una sola vez al abrirlo. La selección busca un fotograma y comprueba que su marca temporal coincida con el índice. Los fotogramas revisados se reutilizan en una caché privada de hasta 32 MiB, con expulsión de los menos recientes; una imagen mayor que ese límite se muestra sin guardarse en la caché. Si el códec no permite una búsqueda exacta, se recurre a lectura secuencial verificada y puede tardar más la primera vez. Las correcciones de la cruz son locales en React y no decodifican ni solicitan de nuevo la imagen. **Cambiar vídeo y liberar la caché** cierra el lector y borra su archivo temporal; también se libera al guardar una serie realizada, cambiar de sesión o de modo. Los lectores caducan tras 30 minutos sin peticiones de vídeo, con comprobación cada 30 segundos, y se cierran al detener normalmente el servidor. Máximo dos vídeos de trabajo por navegador. Si caducan, vuelva a cargarlos y recalcular. No se comparte la caché entre navegadores.

Se usan marcas temporales `CAP_PROP_POS_MSEC` proporcionadas por el decodificador OpenCV, **nunca** `número de fotograma / FPS`. Se comprueba que sean crecientes. Si el backend no proporciona marcas coherentes, el vídeo se rechaza; no se fabrican tiempos. Esta comprobación no prueba por sí sola la exactitud del reloj del vídeo ni del backend: es necesario contrastarla con una referencia independiente, especialmente en vídeo de frecuencia variable, cámara lenta o archivos transcodificados. Una reproducción ralentizada no representa automáticamente el tiempo real de ejecución; utilice el archivo original sin alteración temporal.

La velocidad media concéntrica es el desplazamiento vertical entre fondo y final multiplicado por metros/píxel y dividido por el tiempo real de subida. Se separa bajada y subida mediante los puntos revisados. La pérdida de cada repetición se calcula respecto a la repetición válida más rápida; el indicador de serie es la pérdida de la última repetición válida. La precisión depende de perspectiva, cámara fija, identificación de extremos, calibración y temporización. No se calculan ángulos, profundidad ni probabilidades de fallo.

## Modelo individual y reglas

`twin.py` implementa una regresión lineal interpretable de carga frente a velocidad media de cada serie. Se ajusta con al menos **seis series válidas y tres cargas distintas**, con pendiente negativa. Estas condiciones habilitan el prototipo: no equivalen a validación científica. Solo interpola en el rango de cargas observado; fuera de él muestra datos insuficientes. Se excluyen series planificadas, sin medición, incompletas, con dolor, incidencias o calidad inválida.

Solo se combinan sesiones de la misma variante y del mismo grupo de técnica/equipamiento. Defina grupos distintos ante cambios relevantes y para protocolos no comparables. Repeticiones, esfuerzo, descanso y fatiga pueden alterar la velocidad; el usuario debe mantener un protocolo comparable. La recta no identifica sus efectos causales ni incluye un modelo biomecánico físico de todo el cuerpo. Es un gemelo empírico del comportamiento observado de carga–velocidad.

Cada serie válida actualiza el modelo. Los modelos guardan fecha, cargas de referencia, identificadores de entrenamiento, parámetros y versión calculada a partir de su contenido. Cada decisión guarda una copia de los parámetros y reglas usados en su predicción. El indicador de fatiga muestra pérdida de velocidad, RPE y evolución de velocidad entre series consecutivas válidas a la misma carga. No es diagnóstico. RIR se registra como declaración y su estimación automática permanece desactivada.

El **Asistente de calibración**, en Resumen y Gemelo digital, indica paso a paso si hay perfil, sesión comparable, seis series válidas, tres cargas distintas y relación descendente. Explica qué falta y muestra el progreso. Completar estos pasos habilita una recta experimental, no valida su exactitud ni su recuperación por descanso.

La **Vista del bucle**, en Resumen e Historial y validación, permite elegir una decisión y revisar la serie observada, el modelo guardado, la recomendación/predicción, la decisión humana y el siguiente resultado. Muestra el error y explica si el resultado se incluye en el MAE o si cambió la carga/descanso aplicado. Usa la versión previa guardada, no reajusta retrospectivamente la predicción.

Reglas iniciales, configurables en Gemelo digital:

- Dolor o incidencia relevante: revisión humana, sin aumento ni ajuste automático.
- Datos insuficientes o inválidos: sin ajuste automático.
- Pérdida ≥20 %, RPE ≥9 o RIR declarado =0: proponer reducir la carga un paso y descansar 240 segundos.
- Aumento: únicamente con modelo calibrado, pérdida <10 %, RPE declarado ≤7 y carga propuesta dentro del rango observado.
- En los demás casos medidos: mantener y proponer 180 segundos.
- Paso de 2,5 o 5 kg, limitado a ±5 kg. Umbral de pérdida configurable entre 5 y 50 %.

Son reglas del prototipo, **no garantías de seguridad**. Los descansos propuestos son heurísticos. No existe un modelo de recuperación calibrado. Su exploración opcional usa un supuesto lineal visible de ganancia relativa por 120 segundos y está etiquetada como **simulación no validada**. No alimenta el ajuste, las recomendaciones ni las métricas de precisión.

Se avisa de revisión cuando han transcurrido cuatro semanas desde las primeras observaciones comparables. Ante cambios de técnica/equipamiento, cree un grupo nuevo y recopile nuevas mediciones; un modelo antiguo no debe interpretarse como recalibrado solo porque se abrió una sesión nueva.

## Persistencia, privacidad y demostración

- `data/real.json`: perfil, sesiones, series, evidencia, decisiones y modelos reales.
- `data/demo.json`: historial sintético independiente. El modo demostración comienza con seis series sintéticas para permitir explorar un modelo. Sus métricas nunca se presentan como precisión real.
- `data/videos/real/` y `data/videos/demo/`: vídeos conservados solo por elección del usuario, nombrados por SHA-256. Pueden revisarse en Historial. El análisis no conserva el archivo automáticamente.
- Lectura de vídeos en archivos temporales exclusivos, conservados mientras el lector está activo y borrados al liberarlo. El archivo y el contenido en memoria permiten volver entre análisis y registro; no constituyen un vídeo guardado en el historial. No se reutiliza el `temp.mp4` preexistente ni se sobrescribe.
- Escritura JSON con sustitución atómica, validación de esquema, procedencia, valores finitos, huellas y coherencia de predicción/resultado. No mezcle los dos modos al importar.
- La importación **sustituye** el historial del modo seleccionado después de revisarlo y confirmarlo; descargue una copia previa. El JSON incluye datos personales y anotaciones, pero no los vídeos. Copie también la carpeta de vídeos para trasladarlos a otro equipo.

No hay envío de vídeos o registros a terceros por parte del gemelo. Los archivos se transfieren únicamente entre el navegador y FastAPI en este equipo. La interfaz compilada no carga fuentes, scripts ni analítica de terceros. El enlace OpenPowerlifting es externo y solo se abre por elección del usuario. Los archivos locales no están cifrados: proteja el equipo, permisos y copias; para eliminar los datos, cierre la aplicación y borre su carpeta de datos. No se debe utilizar para varios atletas o usuarios simultáneos. La importación crea una copia previa automática, valida el historial y sustituye solo el modo elegido; sus archivos multimedia no se borran.

## Validación y limitaciones

**Medición:** en Historial y validación está disponible **Comparar medición de vídeo con referencia independiente**. Seleccione una serie registrada con evidencia completa de vídeo revisada e introduzca las velocidades independientes por repetición. Identifique dispositivo, fecha y protocolo (calibración, fase concéntrica y sincronización); confirme independencia y emparejamiento de las mismas repeticiones, en el mismo orden. No copie la predicción del gemelo como referencia. Las series de dispositivo sin anotaciones de vídeo no permiten esta comparación.

Se guardan las referencias junto al historial y se calculan error por repetición, MAE, sesgo firmado (vídeo − referencia), RMSE y número de repeticiones dentro del objetivo inicial ±0,05 m/s. El resumen se separa por dispositivo y protocolo. Cada serie solo admite una referencia activa para evitar duplicar observaciones. La importación valida los emparejamientos y conserva historiales antiguos que todavía no tienen este campo. La comparación no modifica las velocidades del vídeo ni las predicciones del gemelo.

El cálculo de comparación está implementado; **la independencia, exactitud y sincronización de la referencia requieren comprobación humana**. No hay conexión automática a transductores ni certificación de precisión. Complete la evaluación con varias sesiones, condiciones de cámara y anotadores; tenga en cuenta que las repeticiones de una misma serie no son muestras independientes entre sí. En modo demostración estas comparaciones siguen siendo sintéticas y quedan fuera del historial real.

**Predicción:** las decisiones guardan predicciones antes de registrar el siguiente resultado. Historial muestra el número de observaciones válidas y error absoluto medio (MAE). Se excluyen resultados usados en el ajuste previo y resultados sin velocidad válida. Se exige que carga y descanso realmente aplicados coincidan con los decididos; los incumplimientos permanecen en el historial pero no en el MAE. La predicción es únicamente carga–velocidad: esta comprobación no valida una precisión de recuperación por descanso.

El objetivo inicial **±0,05 m/s está pendiente de validación**; no se presenta como precisión alcanzada. MAE no es un intervalo de confianza ni demuestra que cada repetición quede dentro del objetivo. Use evaluación prospectiva, varias sesiones, un número suficiente de observaciones y datos no utilizados para ajustar cada predicción. No utilice la demostración sintética para demostrar exactitud real.

Implementado: registro, persistencia, vídeo opcional, anotación/calibración por clic y teclado, asistente de calibración, comparación contra referencia declarada independiente, ajuste individual, escenarios por carga, recomendaciones por reglas, decisiones y enlace de siguiente resultado, vista del bucle, MAE prospectivo, exportación/importación y modo sintético separado.

Experimental o pendiente: seguimiento automático fiable de barra, validación independiente de medición, validación prospectiva del modelo con deportistas reales, recuperación calibrada, RIR estimado validado, modelo físico del cuerpo, soporte multiusuario y cifrado. Las herramientas YOLO/LSTM históricas no son evidencias de esas capacidades.

## Pruebas y comprobaciones

```powershell
python -m pip install -r requirements-dev.txt
python -m pytest -q
python -m ruff check .
python -m compileall -q app.py server.py twin.py calibration.py video_analysis.py
npm test
npm run lint
npm run build
```

Las pruebas Python cubren cálculos, datos insuficientes, exclusión de variantes y datos sintéticos, dolor e incidencias, recomendaciones, calibración espacial/temporal, caché limitada, búsqueda con tiempos variables, importación/persistencia y cierre del bucle. Las pruebas de FastAPI registran siete series con decisión prospectiva, verifican vídeo con tiempos del decodificador, aislamiento de lectores, revisión inválida, planificación, copias de importación y escrituras de pestañas obsoletas. Vitest y Testing Library comprueban los formularios React, borradores conservados al navegar, errores de guardado, formato decimal, marcación escalada y supuestos de escenarios. Streamlit AppTest sigue verificando la copia histórica; no es el servidor principal. La entrega incluye build real de React, lint de ambos lenguajes y comprobación de la aplicación compilada en navegador. Los datos de las pruebas y de la demostración son sintéticos: no demuestran precisión real.

Verificación de la migración el 02/10/2026: **71 pruebas Python y 11 pruebas React aprobadas**, Ruff y ESLint sin errores, compilación Python y build de Vite correctos. Se recorrieron las seis secciones en el navegador, se registró una decisión y su siguiente resultado en demostración y se comprobó el marcado por clic de un vídeo sintético. La auditoría de dependencias de ejecución de npm no detectó vulnerabilidades en esta comprobación; no equivale a una auditoría completa del sistema.

Para una comprobación rápida, active Modo demostración, compare escenarios, registre una decisión y una nueva serie sintética. Para calibración real, desactive el modo y reúna mediciones válidas de un protocolo comparable; no copie los números de demostración como si fueran mediciones.

## Archivos principales

| Archivo | Función |
|---|---|
| `app.py` | Arranque local de FastAPI en el puerto 8000 |
| `server.py` | API, escrituras con revisión, recursos de vídeo y entrega de React |
| `frontend/` | Seis secciones React, formularios, visor y gráficos locales |
| `package.json` / `package-lock.json` | Dependencias reproducibles, pruebas, lint y build |
| `twin.py` | Cálculos, reglas, modelo, persistencia y trazabilidad |
| `video_analysis.py` | Decodificación local y marcas temporales |
| `workflow.py` | Borradores, transición del análisis al registro y valores de la decisión humana |
| `legacy/app_streamlit.py` | Copia operativa del gemelo anterior en Streamlit |
| `video_picker.py` | Selector de barra/referencia con clic y teclado, sin dependencias añadidas |
| `calibration.py` | Asistente, referencias independientes y errores de medición |
| `legacy_tools.py` | Postura y ranking complementarios |
| `tests/` | Pruebas de dominio, vídeo e interfaz |
| `legacy/` | Copia histórica de la aplicación y documentación originales |

## Preparación del vídeo e interfaz revisada

En Análisis de series hay una guía de grabación con el móvil. La interfaz usa una navegación sin iconos decorativos, títulos por sección, colores sobrios, formularios legibles y accesos directos a registrar una serie o revisar un vídeo. Se conserva el diseño adaptable a móvil y el modo de demostración identificado.

Las nuevas anotaciones realizadas desde React guardan en `evidence.reference` la procedencia de la longitud (medida o ficha del modelo exacto), su descripción y la declaración de tiempo original. Cambiar esos datos invalida la revisión anterior. La API y la importación rechazan procedencias supuestas, descripciones vacías o tiempo no confirmado cuando este campo está presente. Los historiales y clientes anteriores sin este campo siguen siendo compatibles; la ausencia no demuestra que se verificara la escala y debe revisarse antes de usar esas mediciones en una validación científica. Estas confirmaciones son declaraciones humanas, no detección automática de cámara lenta ni verificación automática de fichas.

Verificación de esta mejora el 02/10/2026: **76 pruebas Python y 12 pruebas React aprobadas**, Ruff, ESLint, compilación Python y build de React correctos. Las nuevas pruebas cubren procedencia y tiempo sin confirmar, invalidación de revisión, persistencia en exportación/importación y bloqueo de supuestos desde la interfaz.
