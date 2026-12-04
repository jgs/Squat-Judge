# Índice de la entrega

Guía rápida para quien escribe la memoria o corrige el proyecto: qué pide la asignatura («Entrega y presentación»), dónde está cada cosa en este repositorio y qué falta todavía. Estado a 04/12/2026.

## Lo que pide la entrega

| Se pide | Dónde está | Estado |
| --- | --- | --- |
| Código fuente con README de instalación, ejecución y escenario de demostración | [`README.md`](../README.md): «Inicio rápido» (un comando, `python iniciar.py`) y «Escenario de demostración» | Hecho. Comprobado el 04/12/2026 en una copia limpia |
| Modelos y artefactos necesarios para ejecutar | `data/models/` (tres clasificadores de profundidad), `yolov8n-pose.pt`, `legacy/modelo_squat_biomecanico.h5` | Hecho. No se descarga ningún modelo al usar la aplicación básica |
| Mockups y diagramas, versión inicial y final, con justificación de cambios | [`docs/diseno/`](diseno/README.md) | Hecho. **No consta la revisión del profesor en clase**, que el enunciado exige |
| Memoria con las secciones del enunciado | [`docs/BORRADOR_MEMORIA.md`](BORRADOR_MEMORIA.md) es un borrador para reescribir | **Falta la memoria final**. El borrador marca cada hueco con «[PENDIENTE]» |
| Reparto real del trabajo, si es en pareja | `hitos/sii/evaluacion/contribuciones.csv` (solo cabecera) | **Falta** |
| Trabajo no visible: modelos descartados, entrenamientos fallidos | [`docs/MODELO.md`](MODELO.md) (evolución, candidatas descartadas, resultados con vídeos reales) y [`docs/DATOS.md`](DATOS.md) | Documentado; hay que resumirlo en la memoria |
| Evaluación con al menos tres personas ajenas: guion, observaciones y conclusiones | Guion en `hitos/sii/evaluacion/guion-sesion.md`; observaciones, comparación y cambios en [`hitos/sii/evaluacion/sesiones-usuarios.md`](../hitos/sii/evaluacion/sesiones-usuarios.md) | Hecho con tres personas (U01 a U03). Los tres cambios derivados están aplicados, pero no se han vuelto a probar con participantes |

## Dónde mirar para cada apartado de la memoria

| Apartado | Documentos |
| --- | --- |
| Problema y usuarios | `README.md`, `hitos/sii/02-casos-de-uso.md` |
| Diseño de interacción | `docs/diseno/README.md` (figuras y cambios), `docs/INTERACCION.md`, `hitos/sii/08-interaccion-datos.md` |
| Arquitectura e implementación | `docs/diseno/final/diagramas/` (F02, F04 y F06), «Mapa del código» del `README.md`, `docs/USO.md` |
| Modelos, alternativas descartadas y límites | `docs/MODELO.md`, `docs/DATOS.md` |
| Evaluación con usuarios | `hitos/sii/evaluacion/sesiones-usuarios.md` (sesiones reales), `hitos/sii/07-evaluacion.md` (protocolo), `piloto-sesion-20261203.md` (ensayo técnico, no cuenta como sesión) |
| Accesibilidad | `docs/INTERACCION.md` («Accesibilidad y recuperación»), capturas M12 y M13 de `docs/diseno/final/mockups/` |
| Datos y ética | `hitos/sii/08-interaccion-datos.md`, `docs/DATOS.md`, `docs/USO.md` («Persistencia, privacidad y demostración») |
| Requisitos del enunciado uno por uno | `hitos/sii/06-requisitos.md` |
| Demostración para la presentación | `hitos/sii/05-demostracion.md`, `python iniciar.py --demo` |

## Cosas que la memoria debe decir tal cual

- **La profundidad no es fiable en sentadillas reales con barra.** Con vídeos reales los dos clasificadores se contradicen o se abstienen (`docs/MODELO.md`). La aplicación lo presenta como experimental y nunca da un levantamiento por válido.
- Press banca y peso muerto usan reglas geométricas con cortes propios del prototipo, sin vídeos etiquetados por un experto.
- La velocidad en m/s depende de una referencia de escala que confirma la persona; el seguimiento sigue una textura, no reconoce la barra.
- Las pruebas automáticas comprueban que el software funciona, no su precisión deportiva.
- El proyecto se ha preparado con asistencia de IA. El enunciado restringe ese uso y pide declararlo (`hitos/sii/06-requisitos.md`, R29): hay que aclararlo con el profesor y contarlo en la memoria.

## Cómo comprobar que todo funciona

```bash
python iniciar.py            # instala lo que falte y abre la aplicación
python iniciar.py --demo     # demostración guiada con datos de ejemplo
python iniciar.py --pruebas  # todas las comprobaciones
python empaquetar_entrega.py # crea el ZIP de entrega en data/entrega/ y lo verifica
```
