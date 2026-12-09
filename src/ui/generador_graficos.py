# -*- coding: utf-8 -*-
"""
Generador de figuras de EvaQ (PENDIENTE): red vial, diagrama de Hasse y curvas de Hamming/Monte Carlo.

Las 5 figuras del informe ya están exportadas en docs/figuras/. Este script reproducirá esas figuras
desde el código para poder regenerarlas con otros datos (por ejemplo, el escenario de Chosica).
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import sat_huaicos  # noqa: E402,F401


def main():
    print("Pendiente: ver docs/figuras/ para las figuras ya generadas.")


if __name__ == "__main__":
    main()
