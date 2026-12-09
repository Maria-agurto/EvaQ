import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
import json, random
from sat_huaicos import *

PE = poset_eventos()
T_ESPERADO_ALERTA = 20   # en el escenario base la alerta correcta ocurre en t=20 min
resultados = {}
NSEEDS = 1000
for p in (0.0, 0.01, 0.02, 0.05, 0.10, 0.20):
    fila = {}
    for usar in (False, True):
        err = tot = viol = falsa = tardia = sin_alerta = 0
        for semilla in range(NSEEDS):
            s, _ = correr_escenario(semilla=semilla, p_error=p, usar_hamming=usar)
            err += s.lecturas_erradas; tot += s.lecturas_totales
            if PE.validar_bitacora(s.eventos): viol += 1
            ta = s.eventos.get("alerta_emitida")
            if ta is None: sin_alerta += 1
            elif ta < T_ESPERADO_ALERTA: falsa += 1
            elif ta > T_ESPERADO_ALERTA: tardia += 1
        fila["hamming" if usar else "sin_codigo"] = {
            "lecturas_erradas_pct": 100*err/tot, "bitacora_invalida_pct": 100*viol/NSEEDS,
            "alerta_prematura_pct": 100*falsa/NSEEDS, "alerta_tardia_pct": 100*tardia/NSEEDS,
            "sin_alerta_pct": 100*sin_alerta/NSEEDS}
    resultados[str(p)] = fila

print(f"{'p':>5} | {'config':>10} | {'lect.erradas%':>13} | {'bitacora inv.%':>14} | {'alerta prematura%':>17} | {'alerta tardía%':>14} | {'sin alerta%':>11}")
for p, fila in resultados.items():
    for cfg in ("sin_codigo", "hamming"):
        r = fila[cfg]
        print(f"{p:>5} | {cfg:>10} | {r['lecturas_erradas_pct']:>13.2f} | {r['bitacora_invalida_pct']:>14.1f} | {r['alerta_prematura_pct']:>17.1f} | {r['alerta_tardia_pct']:>14.1f} | {r['sin_alerta_pct']:>11.1f}")
json.dump(resultados, open("experimento.json", "w"))
