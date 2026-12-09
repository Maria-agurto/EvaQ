"""T3. Códec Hamming(7,4), distancia mínima y canal binario simétrico.

Fachada del módulo: reexporta desde sat_huaicos.py, que es la ÚNICA fuente de la lógica.
Así se evita mantener dos copias del mismo código (ver Regla de Oro del README).
"""
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from sat_huaicos import (
    HammingCodec,
    canal_bsc,
    prob_error_palabra_sin_codigo,
    prob_error_palabra_hamming,
    simular_canal,
    transmitir_lectura,
    PASO_MM_H,
)

__all__ = [
    "HammingCodec",
    "canal_bsc",
    "prob_error_palabra_sin_codigo",
    "prob_error_palabra_hamming",
    "simular_canal",
    "transmitir_lectura",
    "PASO_MM_H",
]
