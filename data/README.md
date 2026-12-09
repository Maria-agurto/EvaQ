# data/

| Archivo | Estado | Contenido |
|---|---|---|
| `escenario_base_quebradas.json` | listo | Cuencas Q1–Q3, sectores S1–S4, refugios R1–R3 y 12 tramos. **Sintético.** |
| `serie_lluvias_nino.json` | parcial | Perfiles `base` y `tormenta_extrema`. Falta el perfil `intermitente`. |
| `escenario_chosica_real.json` | **pendiente** | Escenario inspirado en Chosica (Quirio, Carossio). Ver reglas abajo. |

## Reglas
- Si un parámetro no tiene fuente (área, coeficiente de escorrentía, capacidad del cauce, tiempos de recorrido),
  se marca como **ilustrativo**. No llamar "real" a un número inventado.
- Cada valor "oficial" debe llevar su fuente (institución, documento, fecha).
- Hoy el núcleo **no lee** estos JSON: el escenario está definido dentro de `src/sat_huaicos.py`
  (`construir_escenario()`). Falta un cargador en `src/ui/` que construya `Cuenca`, `RedVial`,
  sectores y refugios desde el JSON y los pase a `SistemaAlertaHuaicos` (no requiere modificar el núcleo).
