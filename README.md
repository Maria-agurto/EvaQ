# EvaQ

**Sistema de alerta temprana y evacuación ante huaicos en zonas de quebrada** (modelo discreto).
Proyecto integrador de *Matemática Discreta* (UNMSM · FISI · Ingeniería de Software).

> **Alcance.** Es un modelo didáctico con datos sintéticos. No sustituye a los sistemas oficiales
> (Senamhi, Indeci) ni debe usarse para decisiones en emergencias reales.

## Las 5 técnicas integradas
| Técnica | Dónde |
|---|---|
| Composición de funciones: lluvia → caudal → riesgo → símbolo | `src/core/hidrologia_composicion.py` |
| Máquina de estado finito con histéresis | `src/core/automata_histeresis.py` |
| Teoría de codificación: Hamming(7,4) y canal ruidoso | `src/core/hamming_telemetria.py` |
| Relaciones de orden: poset causal y poset de prioridad (Hasse) | `src/core/poset_orden.py` |
| Grafos: red vial dinámica y Dijkstra | `src/core/grafo_dijkstra.py` |

La lógica vive **solo** en `src/sat_huaicos.py`; los archivos de `src/core/` son fachadas que la reexportan
(una sola fuente de verdad).

## Cómo ejecutar (desde la raíz del repositorio)
Requiere Python 3. El núcleo y las pruebas no necesitan instalar nada.

```bash
python src/sat_huaicos.py                      # demostración completa por consola
python -m unittest discover -s tests -v        # pruebas automáticas
python experimentos/experimento.py             # experimento Monte Carlo (genera experimento.json)
python src/ui/dashboard_visual.py              # panel interactivo (requiere pip install -r requirements.txt)
```
Panel interactivo (opcional): `pip install -r requirements.txt` y luego `python src/ui/dashboard_visual.py`.
    Tiene deslizadores de lluvia, ruido del canal y Hamming activable, y 4 pestañas: red y evacuación,
    alerta en el tiempo, telemetría Hamming y poset causal. Usa un botón «Avanzar 10 min» porque cada paso
    hace avanzar el autómata (tiene memoria).

## Estructura
```
EvaQ/
├── docs/            informe, presentación y figuras/
├── data/            escenarios y series de lluvia (ver data/README.md)
├── src/
│   ├── sat_huaicos.py   núcleo integrado (NO modificar su lógica)
│   ├── core/            fachadas por técnica
│   └── ui/              interfaz y generador de gráficos
├── experimentos/    simulaciones Monte Carlo
└── tests/           pruebas unitarias y de integración
```

## Regla de oro
`src/sat_huaicos.py` debe seguir ejecutable por consola como respaldo para la exposición.
Cualquier interfaz (`src/ui/`) **solo importa** de él, sin cambiar su lógica interna.

## Flujo de trabajo en Git
| Rama | Responsabilidad |
|---|---|
| `main` | Versión estable. Solo se integra por Pull Request con las pruebas en verde. |
| `feature/core-sat` | Núcleo, pruebas y experimentos. |
| `feature/ui-escenario-peru` | Interfaz, escenario de quebrada real y presentación. |

Los archivos `.docx` y `.pptx` **no se fusionan** en Git: que solo una persona edite cada uno a la vez.

## Estado
- [x] Núcleo y pruebas · [x] Informe técnico · [x] Figuras
- [x] Interfaz visual (panel customtkinter) · [ ] Escenario Chosica · [ ] Perfil de lluvia intermitente · [ ] Presentación (PPT)

## Integrantes
- [completar]
- [completar]
