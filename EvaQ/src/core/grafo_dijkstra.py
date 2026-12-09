"""T5. Red vial ponderada dinámica y algoritmo de Dijkstra.

Fachada del módulo: reexporta desde sat_huaicos.py, que es la ÚNICA fuente de la lógica.
Así se evita mantener dos copias del mismo código (ver Regla de Oro del README).
"""
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from sat_huaicos import (
    RedVial,
    FACTOR_TIEMPO,
)

__all__ = [
    "RedVial",
    "FACTOR_TIEMPO",
]
