"""T4. Poset causal (Warshall/Hasse) y poset de prioridad (orden producto).

Fachada del módulo: reexporta desde sat_huaicos.py, que es la ÚNICA fuente de la lógica.
Así se evita mantener dos copias del mismo código (ver Regla de Oro del README).
"""
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from sat_huaicos import (
    PosetCausal,
    poset_eventos,
    poset_prioridad,
)

__all__ = [
    "PosetCausal",
    "poset_eventos",
    "poset_prioridad",
]
