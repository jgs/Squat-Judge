# Guía de uso y desarrollo

Los comandos se ejecutan desde la raíz del proyecto. La evaluación de profundidad requiere los entornos opcionales descritos en [Modelos](MODELO.md).

## Instalación y ejecución

Python 3.11 o superior y Node.js 22.12 o superior (verificado con Python 3.11 y Node.js 24). La forma corta es un solo comando desde la carpeta del proyecto, que instala lo que falte, compila la interfaz, arranca y abre el navegador:

```bash
python iniciar.py
```

`python iniciar.py --demo` abre la demostración guiada, `--pruebas` ejecuta todas las comprobaciones y `--profundidad` añade los entornos opcionales. Los pasos equivalentes a mano, en PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
npm ci
npm run build
python app.py
```

En Linux o macOS cambian solo las dos primeras líneas (`python3 -m venv .venv` y `source .venv/bin/activate`); el [README](../README.md#inicio-rápido) recoge ambos casos, lo que debe verse al arrancar y los problemas típicos. Si el puerto 8000 está ocupado, `python app.py --port 8010`.

Abra `http://127.0.0.1:8000`. FastAPI sirve la interfaz compilada y la API en un solo servidor. Reinicie Python después de la primera compilación o al cambiar el servidor. Las instalaciones iniciales descargan dependencias de los registros habituales; la ejecución del gemelo funciona localmente, sin servicios de pago ni una API de IA. No necesita Streamlit, YOLO, TensorFlow, Ollama o micrófono. La herramienta opcional de postura necesita `ultralytics` y el archivo local `yolov8n-pose.pt`; el servidor no descarga modelos automáticamente.

**Órdenes del juez (opcional).** En «Evaluar sentadilla → Press banca y peso muerto», la aplicación puede buscar en el audio las órdenes «Start», «Press», «Rack» y «Down». Necesita un entorno aparte, para no mezclar dependencias, y descargar una vez el modelo de voz (unos 500 MB):

```powershell
python -m venv .venv-voice
.\.venv-voice\Scripts\python.exe -m pip install -r requirements-voice.txt
.\.venv-voice\Scripts\python.exe judge_commands.py --download
```

Sin ese entorno, todo lo demás funciona igual y el resultado indica que las órdenes no se han analizado. Después de la descarga no se conecta a ningún servicio. La variable `SQUAT_VOICE_PYTHON` permite señalar otro intérprete. El detector de personas de esa misma pantalla usa `yolov8n-pose.pt` con el entorno de postura y `ultralytics` (`requirements-webcam.txt`); si falta, se continúa sin recorte.

Para desarrollo con recarga de React, use dos terminales:

```powershell
# Terminal 1
python -m uvicorn server:app --host 127.0.0.1 --port 8000
# Terminal 2
npm run dev
```

Abra `http://127.0.0.1:5173`; Vite redirige `/api` al servidor local. El comando de compilación carga la configuración de forma nativa para evitar un problema de creación de procesos observado en Windows. No requiere modificar permisos del equipo.

El servidor debe permanecer ligado a `127.0.0.1`, con **un solo proceso trabajador**. Es una aplicación para un atleta y un usuario local; varias pestañas pueden consultar el mismo historial. No tiene autenticación ni cifrado de archivos y no debe exponerse a Internet. La API rechaza orígenes y nombres de host externos y usa una cookie de trabajo HttpOnly/SameSite para separar los vídeos temporales por navegador; esa cookie no constituye autenticación. Las escrituras se serializan y exigen una revisión del historial: una pestaña obsoleta recibe un aviso y conserva su borrador. Para otro atleta use otra carpeta de datos mediante `GEMELO_DATA_DIR`. No ejecute la versión histórica de Streamlit contra los mismos datos a la vez: sus escrituras no participan en este control.

## Webcam: seguimiento de sentadillas en directo

Resultado de la candidata del 08/11: **no se recomienda activarla para juzgar profundidad**. En REHAB26 obtiene 31/37 aciertos, pero en la referencia de Pedro acepta cuatro superficiales. Permanece desactivada por defecto; conservar el modelo anterior tampoco demuestra fiabilidad IPF. La decisión y las predicciones están en `output/yolo-profundidad-20261108/decision.json` y `resultados.json`.

**Candidata YOLO de profundidad (08/11/2026):** el backend admite `SQUAT_LIVE_DEPTH_MODEL=yolo` para ejecutar el clasificador específico `data/models/depth-yolo-bottom-v1-20261108/classifier.npz` sobre cinco extracciones YOLO, sin Holistic. Es una opción experimental, desactivada por defecto. Para una prueba local, establezca `$env:SQUAT_LIVE_DEPTH_MODEL='yolo'` antes de iniciar `python app.py`; quite la variable o use `holistic` para volver al criterio habitual. No ejecute dos servidores en el mismo puerto. El worker de valoración se separa del seguimiento para evitar competir por la misma solicitud y se libera al cerrar o tras inactividad. La candidata valida el hash del detector, el contrato de características y los pesos; conserva «No evaluable» si faltan datos. Su entrenamiento, selección por validación y comparación están en `output/yolo-profundidad-20261108/`. Las etiquetas académicas no certifican profundidad IPF. Consulte los resultados antes de elegirla.

En la pantalla de evaluación de profundidad, seleccione **Webcam en directo → Activar webcam en directo**. Permita la cámara, sitúese de perfil y empiece de pie con hombro, cadera, rodilla y tobillo visibles. Se muestran las articulaciones, la fase del movimiento y un contador geométrico de repeticiones. Al completar la subida se solicita automáticamente una valoración del fondo: **Profundidad suficiente según el modelo**, **Profundidad insuficiente según el modelo**, **No concluyente** o **No evaluable**. **Detener webcam**, cambiar al modo de vídeo o salir del componente libera la cámara y cancela las solicitudes pendientes. También puede reiniciar el contador.

El navegador captura JPEG de hasta 640 píxeles y envía un solo fotograma cada vez a `/api/live/pose`; no acumula una cola de imágenes. Desde el 08/11/2026, un proceso aislado reutiliza **YOLOv8n Pose** en CPU, sin compartir seguimiento temporal entre navegadores. Se usa el Python del servidor, o la ruta absoluta configurada en `SQUAT_YOLO_PYTHON`, con las dependencias opcionales de `requirements-webcam.txt`. El archivo local `yolov8n-pose.pt` se comprueba por SHA256 antes de cargarlo; no se descargan pesos al abrir la cámara. Los 17 puntos COCO se adaptan a los índices corporales compartidos del contador y el visor. Las posiciones que YOLO no estima permanecen con confianza cero; no se inventan articulaciones ni profundidad 3D. Las cajas anidadas con posiciones de cadera y rodilla coincidentes se agrupan como duplicados de la misma persona. Si quedan varias personas distintas, el contador se pausa y pide encuadrar solo al atleta. El análisis del fondo continúa en otro proceso con Holistic 0.10.21 y el entorno de MediaPipe/Python 3.12, compatible con el clasificador actual. Los fotogramas y las articulaciones no se guardan en disco ni se añaden al entrenamiento. El proceso se libera tras inactividad o al cerrar el servidor. La velocidad depende del equipo y la pantalla muestra el tiempo de respuesta.

El contador toma la postura inicial como referencia: tres observaciones estables con rodilla de al menos 145°, o el botón **Calibrar de pie** con una lectura de al menos 135°. Si no aparece **De pie · listo**, póngase de pie y pulse ese botón; conserva el total y descarta el movimiento parcial. La pantalla muestra el ángulo actual, la referencia y el ángulo al que volver para cerrar una repetición.

La flexión comienza tras dos observaciones al menos 20° por debajo de esa referencia. Para contar debe observarse una amplitud mínima de 30°, recuperación de al menos 15° desde el mínimo y dos observaciones de vuelta a menos de 12° de la postura inicial, durante un movimiento de al menos 0,45 segundos. No exige bajar de 120° ni alcanzar 160° absolutos: contar un movimiento y valorar su profundidad son tareas distintas. Solo necesita cadera, rodilla y tobillo fiables (visibilidad ≥0,5); un hombro oculto no impide contar. Las pérdidas de hasta medio segundo pausan el estado sin inventar posiciones; las más largas descartan el movimiento parcial, y saltos entre imágenes de más de 1,5 segundos exigen volver a empezar de pie. Una repetición de más de 20 segundos caduca. Estos umbrales son heurísticos y pueden fallar con encuadres, anatomías u otros movimientos; **no son un criterio de profundidad IPF**. La representación de articulaciones sigue la [documentación oficial de MediaPipe Pose](https://github.com/google-ai-edge/mediapipe/blob/master/docs/solutions/pose.md).

La valoración de profundidad se ejecuta por separado, al terminar la repetición. La captura de JPEG continúa mientras el detector trabaja, con pausas de 50 ms entre capturas (hasta aproximadamente 20 imágenes/s, según equipo). El navegador conserva únicamente en memoria hasta 480 imágenes de los últimos 21 segundos, con un límite de 24 MiB, y hasta 180 observaciones del detector. Busca la cadera más baja observada durante la repetición y selecciona cinco imágenes contiguas de la captura independiente alrededor de ese instante. Basta con que se haya observado una cadera fiable para localizar ese instante; una pérdida fuera del fondo no invalida toda la repetición. Los cinco JPEG reales se envían a `/api/live/depth`. Un segundo proceso aislado extrae **Holistic 0.10.21** para usar el clasificador estático `depth-bottom-v1-20261026`, en lugar de alimentar ese modelo con los puntos de Pose del contador. En esas cinco imágenes se exigen hombro, cadera y rodilla visibles, dimensiones consistentes, tiempos crecientes con huecos de hasta 0,3 segundos y una ventana de hasta 0,8 segundos. No se duplican fotogramas ni se interpola el movimiento. Se mantienen la abstención cuando el fondo no se conserva o no se ve y la zona de clasificación no concluyente entre 0,4 y 0,6. No se determina la profundidad a partir del ángulo de rodilla del contador. La siguiente valoración sustituye a la anterior; la cámara y el contador no esperan a que termine. Detener, calibrar, reiniciar o salir cancela las solicitudes pendientes y libera las imágenes. Nada se añade al historial ni al entrenamiento.

Corrección motivada por una captura del usuario con 946 ms por inferencia: el selector anterior exigía cinco observaciones del detector próximas y descartaba además cualquier pérdida fuera del fondo. La captura independiente permite obtener cinco imágenes cercanas aunque las inferencias estén separadas por casi un segundo. El contador también admite observaciones válidas consecutivas a ese ritmo: la caducidad por pérdida de medio segundo se aplica después de una observación ausente, no a cada inferencia válida lenta. Se mantiene el reinicio si el salto entre inferencias supera 1,5 segundos. Las pruebas cubren estos casos y la continuidad de captura mientras la petición de inferencia está pendiente; no prueban la precisión deportiva.

Este uso en webcam es **experimental**: los cinco instantes están más separados que en los vídeos de entrenamiento y Holistic se ejecuta con imágenes independientes. Los controles locales de visibilidad y geometría no equivalen a la comprobación completa de seguimiento del análisis de vídeo. La referencia de entrenamiento es estándar frente a superficial en REHAB26, no una validación arbitral IPF. El muestreo puede perder el fondo real. El análisis grabado sigue disponible en **Vídeo y grabación** para una revisión más completa. La comprobación real de la API con cinco JPEG de `03y/squat3.mp4` produjo una sugerencia de profundidad suficiente con los pesos previstos y tardó 3,641 s en frío; esto verifica la ejecución, no que la etiqueta sea correcta. Evidencia: `output/atletas-nuevos-20261023/profundidad-directo-api-20261026.json`. No se ha probado aún la valoración con una webcam física.

Comprobación del 26/10/2026: el detector encontró articulaciones en 32/32 fotogramas del clip lateral `03y/squat2_side.mp4`, con respuestas de 47–94 ms después de la carga inicial de unos 2,6 s. El contador dejó ese clip en cero porque no observó una vuelta completa a estar de pie. En otro intervalo de `nihar/side_person13.mp4` solo encontró postura en 6/32 imágenes y no contó la repetición: es un límite de seguimiento, no una prueba satisfactoria del contador. Se verificó también la API real con un JPEG local, el rechazo de imágenes en blanco y dimensiones excesivas, y los casos de contador mediante pruebas automatizadas. **Todavía no se ha probado una webcam física ni validado la precisión del contador con participantes.** Resultados reproducibles en `output/atletas-nuevos-20261023/webcam-fotogramas-reales-20261026.json` y `webcam-repeticion-completa-20261026.json`.

### Ayuda de encuadre y resumen de la captura

La webcam muestra junto al vídeo qué articulaciones necesita recuperar y cuántas de las últimas 30 lecturas tienen hombro, cadera, rodilla y tobillo disponibles. Es disponibilidad del seguimiento a confianza operativa de 0,5, no precisión del veredicto. La guía puede pedir encuadrar una sola persona o mostrar una articulación concreta; no diagnostica lesiones ni certifica el ángulo de cámara.

**Revisa tus repeticiones** conserva en memoria los últimos 50 resultados de esta captura, incluidos los pendientes y cancelados. Muestra suficientes, insuficientes y casos por revisar, con el tiempo desde el inicio detectado hasta la vuelta a la posición de pie. Ese tiempo no es velocidad de la barra ni una segmentación de fases validada. La lectura se fija cuando se recibe el resultado, con la política de referencias utilizada entonces; cambiar las referencias después no reescribe las lecturas previas.

Pulse **Descargar resumen JSON** para conservar voluntariamente resultados, tiempos y metadatos del método, sin vídeo, imágenes ni puntos corporales. No se guarda nada automáticamente en el historial del atleta ni en el entrenamiento. Detener la cámara conserva el resumen para revisarlo; activar otra captura, reiniciar el contador o abandonar la pantalla vacía la memoria correspondiente. Exporte antes si quiere conservarlo. Una valoración interrumpida se registra como cancelada en lugar de quedar pendiente indefinidamente.

### Prueba personal de profundidad

Después de calibrar con dos repeticiones, mantenga las referencias y el encuadre fijos. Realice 12 repeticiones de prueba: cuatro suficientes, cuatro claramente superficiales y cuatro cercanas al límite. Puede hacerlas en grupos y descansar; no necesita barra para esta comprobación. En **Tu revisión** marque su observación tras cada repetición. Si no está seguro, use **Dudosa** o **No se aprecia**, sin inventar una etiqueta binaria. Anote aparte cualquier repetición que el contador omita.

Las filas utilizadas como referencias de calibración quedan excluidas automáticamente. **Resultado de la prueba** compara solo etiquetas humanas suficientes/superficiales contra resultados terminados, separando coincidencias, superficiales aceptadas, buenas rechazadas y abstenciones. Las revisiones dudosas o no visibles se conservan sin atribuirles aciertos o fallos. El JSON exportado incluye estas revisiones y el desglose. No cambie las referencias a mitad de la prueba; si las ajusta, empiece una captura nueva para separar criterios.

Es una comprobación personal asistida: el resultado automático está visible al etiquetar y las etiquetas las proporciona el usuario. No es una validación ciega, independiente, arbitral ni una evaluación con nuevos atletas. La muestra tampoco incluye automáticamente repeticiones que el contador no haya detectado. No se ha realizado la prueba física hasta que la persona complete las repeticiones y aporte su revisión.

### Referencias de profundidad para el mismo encuadre

Si las superficiales quedan como no concluyentes, puede ajustar la separación para su sesión en **Ajustar la profundidad a tu encuadre**. Haga una repetición que usted considere suficiente y pulse **Marcar última como suficiente** después de recibir su resultado. Haga otra claramente superficial y pulse **Marcar última como superficial**. No use la misma repetición para ambas etiquetas. Después compruebe la respuesta con repeticiones nuevas, distintas de las dos referencias. Esas etiquetas son declaraciones del usuario; el sistema no verifica que cumplan el criterio IPF.

Las referencias deben proceder del mismo modelo. Se prefiere la diferencia relativa entre centros de cadera y rodilla normalizada por la longitud proyectada del muslo: debe separar ambas referencias al menos 0,1. Si esa medida no está disponible en ambas, se admite el índice del modelo con separación mínima de 0,05. El criterio exigente sitúa el corte al 85 % del recorrido desde la referencia superficial hacia la suficiente; su margen es el 5 % de la separación, limitado a 0,02 para la medida geométrica y 0,03 para el índice. Es una regla experimental relativa a tus etiquetas, no una medición de las superficies IPF ni una probabilidad calibrada. Si las referencias son incompatibles, se bloquea el ajuste y no se vuelve silenciosamente a aceptar con el criterio general. Usa como referencia suficiente la profundidad mínima que quieras exigir. Los resultados personalizados indican **según tus referencias** y conservan «No evaluable» ante pérdidas de seguimiento. Las referencias viven en memoria, sin guardar imágenes ni añadirlas al entrenamiento. Reiniciar la webcam, recargar o volver a calibrar la posición de pie borra las referencias; reiniciar solo el contador las conserva. Cambiar de atleta o encuadre exige borrar y repetir las referencias.

No se ha aumentado globalmente el umbral de rechazo: en 35 registros de desarrollo de validación, pasarlo de 0,4 a 0,5 añadía tres rechazos de buenas sin reconocer más superficiales; a 0,55 añadía cinco. Esos datos ya se habían utilizado en el desarrollo y no constituyen una prueba nueva de webcam. La auditoría reproducible está en `output/atletas-nuevos-20261023/auditoria-umbral-directo-20261026.json`. El ajuste por referencias debe evaluarse con nuevos ejemplos del usuario; no se ha demostrado aún su precisión.

## Flujo completo: observa → asimila → predice → actúa

1. En **Resumen**, guarde el nombre o alias y la masa corporal del atleta.
2. En **Sesión actual**, cree una sesión con fecha, ejercicio (sentadilla, press banca o peso muerto), variante, notas y grupo de técnica/equipamiento comparable. Cree series planificadas o registre directamente una realizada. Una serie realizada puede enlazarse a una planificación.
3. Registre carga, repeticiones, descanso realmente aplicado **antes** de la serie, RPE opcional (percepción de esfuerzo de 1 a 10), RIR opcional (repeticiones en reserva declaradas), dolor e incidencias. Puede adjuntar un vídeo y elegir conservarlo localmente.
4. Introduzca velocidades medidas por un dispositivo independiente identificando dispositivo/protocolo, o pulse **Analizar el vídeo de esta serie** dentro del formulario: conserva carga, descanso, esfuerzo, notas e incidencias y traslada el vídeo adjunto al análisis. Después de revisar, **Confirmar revisión y registrar serie** vuelve al formulario con procedencia y repeticiones preparadas. Pulse **Guardar serie** para conservarla y ver su recomendación. Use punto y coma para separar las velocidades de dispositivo y coma decimal: `0,60;0,56;0,52`. Las series sin medición son registros del usuario y no calibran velocidad.
5. **Gemelo digital** muestra referencias por carga, modelo actual, su versión e indicadores de fatiga. **Simulación de escenarios** compara cambios de 0, ±2,5 y ±5 kg y descansos de 120/240 segundos.
6. Revise la recomendación y sus motivos. Registre **Aceptar**, **Modificar** o **Rechazar**, junto con la carga y el descanso que ha decidido aplicar. Rechazar una recomendación también permite guardar su propia decisión. La predicción utiliza la carga decidida y conserva la versión previa del modelo.
7. La decisión humana rellena carga y descanso de la siguiente serie, que siguen siendo editables para registrar lo realmente aplicado. Registre la siguiente serie realizada de esa misma sesión. Se enlaza automáticamente a la decisión de la serie inmediatamente anterior. Se guardan por separado carga/descanso decididos, realmente aplicados y resultado observado. Después se actualiza el modelo. Cada nueva serie empieza sin medición, dolor ni incidencias preseleccionados: revise y registre esos datos de nuevo.
8. Consulte **Historial y validación** y exporte JSON. Se conserva la decisión aunque el resultado sea inválido o carezca de medición; ese resultado no cuenta para medir precisión.

Las series planificadas no cierran decisiones. Una decisión nunca se enlaza a otra sesión. Si omite registrar una decisión antes de la siguiente serie, no se reconstruye una predicción retroactiva.

El borrador de cada serie se conserva al cambiar entre las siete secciones, también desde la navegación lateral. El botón **Analizar el vídeo de esta serie** abre directamente el visor y **Confirmar revisión y registrar serie** vuelve al formulario. Cada sesión y modo tiene su propio borrador. El texto del borrador (carga, repeticiones, descanso, notas) también sobrevive a recargar la pestaña; se pierde al cerrarla. El vídeo de trabajo y sus marcas viven solo en la memoria de la página: guarde la serie antes de recargar o cerrar. Cambiar de sesión o de modo libera el vídeo de trabajo y, si hay marcas sin guardar, la aplicación pide confirmación antes; si vuelve, deberá cargarlo de nuevo para medir. Las series guardadas permanecen en disco.

## Medición de vídeo y calibración

El flujo combina **anotación manual y propuestas de seguimiento visual revisables**. Las propuestas se incorporan únicamente tras revisión humana; no hay detección semántica automática de la barra. En **Análisis de series**:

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

Solo se combinan sesiones del mismo ejercicio, la misma variante y el mismo grupo de técnica/equipamiento. En press banca la barra se mide igual que en sentadilla (bajada hasta el pecho y subida); en peso muerto la barra sube primero y la velocidad se calcula del inicio al bloqueo. La evaluación de profundidad y la webcam son solo para sentadilla. Los historiales anteriores, sin campo de ejercicio, se leen como sentadilla. Defina grupos distintos ante cambios relevantes y para protocolos no comparables. Repeticiones, esfuerzo, descanso y fatiga pueden alterar la velocidad; el usuario debe mantener un protocolo comparable. La recta no identifica sus efectos causales ni incluye un modelo biomecánico físico de todo el cuerpo. Es un gemelo empírico del comportamiento observado de carga–velocidad.

Cada serie válida actualiza el modelo. Los modelos guardan fecha, cargas de referencia, identificadores de entrenamiento, parámetros y versión calculada a partir de su contenido. Cada decisión guarda una copia de los parámetros y reglas usados en su predicción. El indicador de fatiga muestra pérdida de velocidad, RPE y evolución de velocidad entre series consecutivas válidas a la misma carga. No es diagnóstico. RIR se registra como declaración y su estimación automática permanece desactivada.

El **Asistente de calibración**, en Resumen y Gemelo digital, indica paso a paso si hay perfil, sesión comparable, seis series válidas, tres cargas distintas y relación descendente. Explica qué falta y muestra el progreso. Completar estos pasos habilita una recta experimental, no valida su exactitud ni su recuperación por descanso.

La **Vista del bucle**, en Resumen e Historial y validación, permite elegir una decisión y revisar la serie observada, el modelo guardado, la recomendación/predicción, la decisión humana y el siguiente resultado. Muestra el error y explica si el resultado se incluye en el MAE o si cambió la carga/descanso aplicado. Usa la versión previa guardada, no reajusta retrospectivamente la predicción.

Reglas iniciales, configurables en Gemelo digital:

- Dolor o incidencia relevante: revisión humana, sin aumento ni ajuste automático.
- Datos insuficientes o inválidos: sin ajuste automático.
- Pérdida ≥20 %, RPE ≥9 o RIR declarado =0: proponer reducir la carga un paso y descansar 240 segundos.
- Aumento: únicamente con modelo calibrado, pérdida <10 %, RPE declarado ≤7 y carga propuesta dentro del rango observado.
- «Calibrado» solo significa que hay datos para trazar una recta (seis series válidas, tres cargas y pendiente negativa). La aplicación muestra además qué parte de la variación de velocidad entre series explica esa recta (R²). Si explica menos de la mitad, la dispersión es demasiado grande y no se propone aumentar con ella. El umbral de 0,5 es una decisión de diseño del prototipo, no un valor validado.
- En los demás casos medidos: mantener y proponer 180 segundos.
- Paso de 2,5 o 5 kg, limitado a ±5 kg. Umbral de pérdida configurable entre 5 y 50 %.

Son reglas del prototipo, **no garantías de seguridad**. Los descansos propuestos son heurísticos. No existe un modelo de recuperación calibrado. Su exploración opcional usa un supuesto lineal visible de ganancia relativa por 120 segundos y está etiquetada como **simulación no validada**. No alimenta el ajuste, las recomendaciones ni las métricas de precisión.

Se avisa de revisión cuando han transcurrido cuatro semanas desde las primeras observaciones comparables. Ante cambios de técnica/equipamiento, cree un grupo nuevo y recopile nuevas mediciones; un modelo antiguo no debe interpretarse como recalibrado solo porque se abrió una sesión nueva.

## Persistencia, privacidad y demostración

- `data/real.json`: perfil, sesiones, series, evidencia, decisiones y modelos reales.
- `data/demo.json`: historial sintético independiente. El modo demostración comienza con tres sesiones sintéticas (press banca, peso muerto y sentadilla) de seis series cada una para permitir explorar un modelo por ejercicio; la de sentadilla queda seleccionada. Sus métricas nunca se presentan como precisión real.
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

`python iniciar.py --pruebas` instala las dependencias de desarrollo y ejecuta todo lo siguiente (salvo `compileall`) más el recorrido automático de la demostración. A mano:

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

Para una comprobación rápida, active Modo demostración, compare escenarios, registre una decisión y una nueva serie sintética. Para calibración real, desactive el modo y reúna mediciones válidas de un protocolo comparable; no copie los números de demostración como si fueran mediciones.

## Archivos principales

| Archivo | Función |
|---|---|
| `app.py` | Arranque local de FastAPI en el puerto 8000 |
| `server.py` | API, escrituras con revisión, recursos de vídeo y entrega de React |
| `frontend/` | Interfaz React, formularios, visor y gráficos locales |
| `package.json` / `package-lock.json` | Dependencias reproducibles, pruebas, lint y build |
| `twin.py` | Cálculos, reglas, modelo, persistencia y trazabilidad |
| `video_analysis.py` | Decodificación local y marcas temporales |
| `legacy/workflow.py` | Borradores, transición del análisis al registro y valores de la decisión humana |
| `legacy/app_streamlit.py` | Copia operativa del gemelo anterior en Streamlit |
| `legacy/video_picker.py` | Selector de barra/referencia con clic y teclado, sin dependencias añadidas |
| `calibration.py` | Asistente, referencias independientes y errores de medición |
| `legacy/legacy_tools.py` | Postura y ranking complementarios |
| `tests/` | Pruebas de dominio, vídeo e interfaz |
| `legacy/` | Copia histórica de la aplicación y documentación originales |

## Preparación del vídeo e interfaz revisada

En Análisis de series hay una guía de grabación con el móvil. La interfaz usa una navegación sin iconos decorativos, títulos por sección, colores sobrios, formularios legibles y accesos directos a registrar una serie o revisar un vídeo. Se conserva el diseño adaptable a móvil y el modo de demostración identificado.

Las nuevas anotaciones realizadas desde React guardan en `evidence.reference` la procedencia de la longitud (medida o ficha del modelo exacto), su descripción y la declaración de tiempo original. Cambiar esos datos invalida la revisión anterior. La API y la importación rechazan procedencias supuestas, descripciones vacías o tiempo no confirmado cuando este campo está presente. Los historiales y clientes anteriores sin este campo siguen siendo compatibles; la ausencia no demuestra que se verificara la escala y debe revisarse antes de usar esas mediciones en una validación científica. Estas confirmaciones son declaraciones humanas, no detección automática de cámara lenta ni verificación automática de fichas.

Verificación de esta mejora el 02/10/2026: **76 pruebas Python y 12 pruebas React aprobadas**, Ruff, ESLint, compilación Python y build de React correctos. Las nuevas pruebas cubren procedencia y tiempo sin confirmar, invalidación de revisión, persistencia en exportación/importación y bloqueo de supuestos desde la interfaz.

## Evaluar una sentadilla con cámara o vídeo

Abra **Evaluar sentadilla**, sin necesidad de crear una sesión. Cargue un clip de una repetición completa o pulse **Abrir cámara**, **Grabar repetición** y **Terminar grabación**. La cámara no graba audio y se libera al terminar o salir de la sección. Compruebe el plano lateral y la visibilidad de cadera y rodilla, marque la revisión y pulse **Evaluar repetición**. Para un vídeo con varias repeticiones, seleccione un intervalo en el desplegable. El análisis utiliza los tiempos del vídeo decodificado; no utiliza el tiempo de grabación del navegador para calcular métricas. Límite: 100 MB, clip de dos minutos e intervalo de hasta 60 segundos.

La evaluación llama al clasificador experimental de lado visible en un proceso local. Requiere el modelo y los entornos de `docs/MODELO.md`. Se busca `.venv-training` o Python 3.12 mediante el lanzador de Windows; puede especificarse `SQUAT_DEPTH_PYTHON` y, para separar la extracción, `SQUAT_POSE_PYTHON`. No se descargan modelos ni se añaden estos clips a entrenamiento o al historial. Los archivos temporales se eliminan al acabar una ejecución normal. Los resultados son sugerencias de clase o abstenciones, **no certificaciones IPF**. La interfaz muestra cámara en directo, pero clasifica después de grabar una repetición; no segmenta automáticamente series ni juzga continuamente en tiempo real.

**Escuchar resultado** usa una voz española local del navegador, si está disponible, sin reconocimiento de voz ni servicios externos. La captura real de cámara y la síntesis de voz deben comprobarse en el dispositivo del usuario; las pruebas automatizadas verifican revisión, liberación de cámara, mensajes y conexión al adaptador. La medición calibrada de velocidad sigue en **Análisis de series**.

## Comandos de interacción

Si el navegador indica que el idioma es descargable, se ofrece «Descargar castellano para voz local». La descarga solo empieza al pulsar ese botón; después hay que pulsar «Hablar en castellano» para iniciar el micrófono. Si el idioma aparece como no disponible, esta opción no puede instalarlo.

La web incluye «Comandos por voz o texto». Escriba «Abre el análisis», «Prepara una serie de 150 kilos y 3 repeticiones» o «Pon el descanso en 4 minutos». Revise la acción propuesta y pulse «Aplicar comando revisado». Esto prepara el borrador; no guarda series ni acepta recomendaciones automáticamente. Los números de carga y repeticiones deben reconocerse como cifras. No se deduce esfuerzo, dolor ni validez por voz.

«Hablar en castellano» comprueba primero el reconocimiento **local** y el paquete es-ES del navegador. Si no están disponibles, se mantienen los comandos escritos. No hay alternativa automática mediante servicios externos ni descarga automática del paquete. El micrófono requiere permiso y un contexto compatible (localhost o HTTPS). La compatibilidad y el reconocimiento real en el móvil y con ruido de gimnasio están pendientes de prueba; los tests usan un motor simulado para verificar permisos lógicos, revisión y procesamiento local.


## Documentación técnica

Consulta [modelos y entrenamiento](MODELO.md), [datos y anotación](DATOS.md) e [interacción y asignatura](INTERACCION.md). Los wireframes, diagramas y entregables están en [el dossier SII](../hitos/sii/index.html).
