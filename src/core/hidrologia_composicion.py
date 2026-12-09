"""T1. Método racional y composición de funciones (f ∘ g ∘ h)(i).

Fachada del módulo: reexporta desde sat_huaicos.py, que es la ÚNICA fuente de la lógica.
Así se evita mantener dos copias del mismo código (ver Regla de Oro del README).
"""
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from sat_huaicos import (
    Cuenca,
    h_lluvia_a_caudal,
    g_caudal_a_riesgo,
    f_riesgo_a_simbolo,
    componer,
    funcion_riesgo,
    evaluar_riesgo,
    SIMBOLOS,
    UMBRALES_RIESGO,
)

__all__ = [
    "Cuenca",
    "h_lluvia_a_caudal",
    "g_caudal_a_riesgo",
    "f_riesgo_a_simbolo",
    "componer",
    "funcion_riesgo",
    "evaluar_riesgo",
    "SIMBOLOS",
    "UMBRALES_RIESGO",
]
