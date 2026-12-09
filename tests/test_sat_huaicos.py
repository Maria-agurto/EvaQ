# -*- coding: utf-8 -*-
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
import random
import unittest

from sat_huaicos import (
    Cuenca, h_lluvia_a_caudal, g_caudal_a_riesgo, f_riesgo_a_simbolo, evaluar_riesgo,
    funcion_riesgo, componer, AutomataEstacion, HammingCodec, canal_bsc, simular_canal,
    prob_error_palabra_sin_codigo, prob_error_palabra_hamming, transmitir_lectura,
    PosetCausal, poset_eventos, poset_prioridad, RedVial, construir_escenario,
    correr_escenario, lluvias_tormenta_extrema, SIMBOLOS, NIVELES,
)

Q1 = Cuenca("Quebrada Alta", 2.5, 0.80, 22.0)


class TestComposicionFunciones(unittest.TestCase):
    def test_valor_conocido(self):
        q, r, s = evaluar_riesgo(40, Q1)
        self.assertAlmostEqual(q, 0.278 * 0.8 * 40 * 2.5, places=9)   # 22.24 m3/s
        self.assertAlmostEqual(r, q / 22.0, places=9)
        self.assertEqual(s, "R3")

    def test_lluvia_cero(self):
        self.assertEqual(evaluar_riesgo(0, Q1), (0.0, 0.0, "R0"))

    def test_umbrales_pertenecen_al_nivel_superior(self):
        self.assertEqual(f_riesgo_a_simbolo(0.3999), "R0")
        self.assertEqual(f_riesgo_a_simbolo(0.40), "R1")
        self.assertEqual(f_riesgo_a_simbolo(0.70), "R2")
        self.assertEqual(f_riesgo_a_simbolo(1.00), "R3")
        self.assertEqual(f_riesgo_a_simbolo(50.0), "R3")

    def test_composicion_formal_equivale_a_pasos_explicitos(self):
        compuesta = funcion_riesgo(Q1)
        for i in range(0, 80, 5):
            self.assertEqual(compuesta(i), evaluar_riesgo(i, Q1)[2])

    def test_componer_orden(self):
        self.assertEqual(componer(lambda x: x + 1, lambda x: x * 2)(3), 7)   # f(g(3)) = 6 + 1

    def test_monotonia(self):
        niveles = [SIMBOLOS.index(evaluar_riesgo(i, Q1)[2]) for i in range(0, 121)]
        self.assertEqual(niveles, sorted(niveles))

    def test_entradas_invalidas(self):
        with self.assertRaises(ValueError):
            h_lluvia_a_caudal(-1, Q1)
        with self.assertRaises(ValueError):
            Cuenca("x", 0, 0.5, 10)
        with self.assertRaises(ValueError):
            Cuenca("x", 1, 1.5, 10)
        with self.assertRaises(ValueError):
            Cuenca("x", 1, 0.5, 0)


class TestAutomata(unittest.TestCase):
    def test_delta_total_para_varios_N(self):
        for n in (1, 2, 3, 5):
            a = AutomataEstacion(n)
            self.assertTrue(a.es_total(), f"δ no total con N={n}")
            self.assertEqual(len(a.delta), len(a.Q) * len(a.Sigma))

    def test_cantidad_de_estados(self):
        self.assertEqual(len(AutomataEstacion(2).Q), 7)   # 4 niveles + 3 estados *_BAJANDO_1
        self.assertEqual(len(AutomataEstacion(1).Q), 4)

    def test_escalada_inmediata_desde_cualquier_estado(self):
        for q in AutomataEstacion(2).Q:
            a = AutomataEstacion(2)
            a.estado = q
            a.procesar("R3")
            self.assertEqual(a.estado, "EMERGENCIA", f"desde {q}")

    def test_cae_directo_a_emergencia_desde_normal(self):    # el bug que tuvo el proyecto previo
        a = AutomataEstacion()
        self.assertEqual(a.procesar("R3"), "EMERGENCIA")

    def test_descenso_gradual_un_nivel_por_vez(self):
        a = AutomataEstacion(2)
        a.procesar("R3")
        for s in ("R0", "R0", "R0", "R0", "R0", "R0"):
            a.procesar(s)
        self.assertEqual(a.historial, [
            "NORMAL", "EMERGENCIA", "EMERGENCIA_BAJANDO_1", "ALERTA", "ALERTA_BAJANDO_1",
            "VIGILANCIA", "VIGILANCIA_BAJANDO_1", "NORMAL"])

    def test_histeresis_evita_parpadeo(self):
        a = AutomataEstacion(2)
        a.procesar("R2")
        for s in ("R1", "R2", "R1", "R2", "R1", "R2"):
            a.procesar(s)
            self.assertGreaterEqual(a.nivel_actual, 2, "el nivel de alerta no debe caer por lecturas alternadas")

    def test_una_lectura_corrupta_no_baja_la_alerta(self):
        a = AutomataEstacion(2)
        a.procesar("R2")
        a.procesar("R0")           # lectura corrupta aislada
        self.assertEqual(a.nivel_actual, 2)
        a.procesar("R2")
        self.assertEqual(a.estado, "ALERTA")

    def test_sin_histeresis_si_N_es_1(self):
        a = AutomataEstacion(1)
        a.procesar("R3")
        self.assertEqual(a.procesar("R0"), "ALERTA")

    def test_simbolo_invalido_se_rechaza(self):
        a = AutomataEstacion()
        with self.assertRaises(ValueError):
            a.procesar("R9")
        with self.assertRaises(ValueError):
            a.acepta(["R1", "XX"])
        self.assertEqual(a.estado, "NORMAL")      # no se contaminó el estado

    def test_lenguaje_aceptado(self):
        a = AutomataEstacion(2)
        self.assertTrue(a.acepta(["R1", "R3"]))
        self.assertTrue(a.acepta(["R3", "R0"]))           # EMERGENCIA_BAJANDO_1 sigue en F
        self.assertFalse(a.acepta(["R3", "R0", "R0"]))    # ya bajó a ALERTA
        self.assertFalse(a.acepta(["R1", "R2", "R1"]))
        self.assertFalse(a.acepta([]))

    def test_acepta_no_modifica_estado(self):
        a = AutomataEstacion()
        a.procesar("R2")
        a.acepta(["R3", "R3"])
        self.assertEqual(a.estado, "ALERTA")

    def test_estado_inicial_y_reinicio(self):
        a = AutomataEstacion()
        a.procesar("R3")
        a.reiniciar()
        self.assertEqual((a.estado, a.historial), ("NORMAL", ["NORMAL"]))

    def test_N_invalido(self):
        with self.assertRaises(ValueError):
            AutomataEstacion(0)


class TestHamming(unittest.TestCase):
    def test_ida_y_vuelta_de_los_16_valores(self):
        for v in range(16):
            bits = HammingCodec.valor_a_bits(v)
            rec, s = HammingCodec.decode_and_correct(HammingCodec.encode_nibble(bits))
            self.assertEqual((rec, s), (bits, 0))

    def test_distancia_minima_y_capacidades(self):
        self.assertEqual(HammingCodec.distancia_minima(), 3)
        self.assertEqual(HammingCodec.capacidad_correctora(), 1)
        self.assertEqual(HammingCodec.capacidad_deteccion(), 2)

    def test_corrige_todos_los_errores_simples(self):
        total = ok = 0
        for v in range(16):
            cw = HammingCodec.encode_nibble(HammingCodec.valor_a_bits(v))
            for pos in range(7):
                rx = list(cw)
                rx[pos] ^= 1
                rec, s = HammingCodec.decode_and_correct(rx)
                total += 1
                ok += int(rec == HammingCodec.valor_a_bits(v) and s == pos + 1)
        self.assertEqual((ok, total), (112, 112))

    def test_errores_dobles_nunca_se_recuperan(self):
        """Limitación documentada: con 2 errores el decodificador siempre produce un dato incorrecto."""
        total = ok = 0
        for v in range(16):
            cw = HammingCodec.encode_nibble(HammingCodec.valor_a_bits(v))
            for i in range(7):
                for j in range(i + 1, 7):
                    rx = list(cw)
                    rx[i] ^= 1
                    rx[j] ^= 1
                    rec, _ = HammingCodec.decode_and_correct(rx)
                    total += 1
                    ok += int(rec == HammingCodec.valor_a_bits(v))
        self.assertEqual((ok, total), (0, 336))

    def test_distancia_hamming(self):
        self.assertEqual(HammingCodec.distancia_hamming([1, 0, 1], [1, 1, 0]), 2)
        with self.assertRaises(ValueError):
            HammingCodec.distancia_hamming([1], [1, 0])

    def test_entradas_invalidas(self):
        with self.assertRaises(ValueError):
            HammingCodec.encode_nibble([1, 0, 1])
        with self.assertRaises(ValueError):
            HammingCodec.encode_nibble([1, 0, 1, 2])
        with self.assertRaises(ValueError):
            HammingCodec.decode_and_correct([1] * 6)
        with self.assertRaises(ValueError):
            HammingCodec.valor_a_bits(16)

    def test_canal_extremos(self):
        rng = random.Random(1)
        bits = [1, 0, 1, 1, 0, 1, 0]
        self.assertEqual(canal_bsc(bits, 0.0, rng), bits)
        self.assertEqual(canal_bsc(bits, 1.0, rng), [1 - b for b in bits])
        with self.assertRaises(ValueError):
            canal_bsc(bits, 1.5, rng)

    def test_probabilidades_teoricas_coinciden_con_monte_carlo(self):
        for p in (0.02, 0.05, 0.10):
            sin, con = simular_canal(p, 30000, random.Random(11))
            self.assertAlmostEqual(sin, prob_error_palabra_sin_codigo(p), delta=0.01)
            self.assertAlmostEqual(con, prob_error_palabra_hamming(p), delta=0.01)

    def test_hamming_mejora_a_p_bajo(self):
        for p in (0.01, 0.05, 0.10):
            self.assertLess(prob_error_palabra_hamming(p), prob_error_palabra_sin_codigo(p))

    def test_punto_de_cruce_en_p_0_5(self):
        """Honestidad del modelo: Hamming ayuda si p < 0.5, empata en p = 0.5 y perjudica si p > 0.5."""
        self.assertAlmostEqual(prob_error_palabra_hamming(0.5), prob_error_palabra_sin_codigo(0.5), places=12)
        self.assertGreater(prob_error_palabra_hamming(0.6), prob_error_palabra_sin_codigo(0.6))
        self.assertLess(prob_error_palabra_hamming(0.45), prob_error_palabra_sin_codigo(0.45))

    def test_telemetria_sin_ruido_es_exacta(self):
        rng = random.Random(3)
        for i in (0, 5, 20, 40, 75):
            self.assertEqual(transmitir_lectura(i, 0.0, rng)[0], i)
            self.assertEqual(transmitir_lectura(i, 0.0, rng, usar_hamming=False)[0], i)

    def test_telemetria_satura_en_75(self):
        self.assertEqual(transmitir_lectura(200, 0.0, random.Random(0))[0], 75.0)
        with self.assertRaises(ValueError):
            transmitir_lectura(-1, 0.0, random.Random(0))


class TestPoset(unittest.TestCase):
    def setUp(self):
        self.p = PosetCausal(["a", "b", "c", "d"])
        self.p.agregar_precedencia("a", "b")
        self.p.agregar_precedencia("b", "c")

    def test_propiedades_de_orden_parcial(self):
        self.assertTrue(self.p.es_reflexiva())
        self.assertTrue(self.p.es_antisimetrica())
        self.assertTrue(self.p.es_transitiva())
        self.assertTrue(self.p.es_orden_parcial_valido())

    def test_cierre_transitivo(self):
        self.assertTrue(self.p.precede("a", "c"))

    def test_hasse_omite_aristas_redundantes(self):
        self.assertEqual(self.p.relacion_cobertura(), [("a", "b"), ("b", "c")])

    def test_ciclo_se_rechaza_y_no_corrompe(self):
        antes = set(self.p.relacion)
        with self.assertRaises(ValueError):
            self.p.agregar_precedencia("c", "a")
        self.assertEqual(self.p.relacion, antes)
        self.assertTrue(self.p.es_orden_parcial_valido())

    def test_elemento_desconocido(self):
        with self.assertRaises(ValueError):
            self.p.agregar_precedencia("a", "z")

    def test_repetidos(self):
        with self.assertRaises(ValueError):
            PosetCausal(["a", "a"])

    def test_minimales_maximales_incomparables(self):
        self.assertEqual(set(self.p.minimales()), {"a", "d"})
        self.assertEqual(set(self.p.maximales()), {"c", "d"})
        self.assertIn(("a", "d"), self.p.pares_incomparables())

    def test_extension_lineal_respeta_el_orden(self):
        orden = self.p.extension_lineal()
        for (x, y) in self.p.relacion:
            if x != y:
                self.assertLess(orden.index(x), orden.index(y))
        self.assertEqual(sorted(orden), ["a", "b", "c", "d"])

    def test_extension_lineal_desempate(self):
        orden = self.p.extension_lineal(clave=lambda e: 0 if e == "d" else 1)
        self.assertEqual(orden[0], "d")

    def test_poset_de_eventos_valido(self):
        pe = poset_eventos()
        self.assertTrue(pe.es_orden_parcial_valido())
        self.assertEqual(len(pe.relacion_cobertura()), 10)
        self.assertEqual(pe.minimales(), ["lluvia_intensa"])
        self.assertTrue(pe.precede("lluvia_intensa", "llegada_refugio"))
        self.assertFalse(pe.comparables("huaico", "alerta_emitida"))   # la alerta no es consecuencia del huaico

    def test_bitacora_valida_e_invalida(self):
        pe = poset_eventos()
        self.assertEqual(pe.validar_bitacora({"lluvia_intensa": 0, "deteccion": 0, "alerta_emitida": 10}), [])
        malas = pe.validar_bitacora({"lluvia_intensa": 30, "deteccion": 10})
        self.assertEqual(malas, [("lluvia_intensa", "deteccion", 30, 10)])
        with self.assertRaises(ValueError):
            pe.validar_bitacora({"evento_inventado": 1})

    def test_prioridad_es_orden_parcial_con_incomparables(self):
        pp = poset_prioridad({"X": (3, 2), "Y": (2, 3), "Z": (3, 3), "W": (1, 1)})
        self.assertTrue(pp.es_orden_parcial_valido())
        self.assertFalse(pp.comparables("X", "Y"))        # más riesgo vs. más vulnerabilidad
        self.assertTrue(pp.precede("Z", "X") and pp.precede("Z", "Y"))
        self.assertTrue(pp.precede("X", "W") and pp.precede("Y", "W"))
        self.assertEqual(pp.extension_lineal()[0], "Z")
        self.assertEqual(pp.extension_lineal()[-1], "W")

    def test_prioridad_pares_iguales_son_incomparables(self):
        pp = poset_prioridad({"A": (2, 2), "B": (2, 2)})
        self.assertTrue(pp.es_orden_parcial_valido())
        self.assertFalse(pp.comparables("A", "B"))


class TestGrafo(unittest.TestCase):
    def setUp(self):
        self.red, *_ = construir_escenario()
        self.libre = {"Q1": 0, "Q2": 0, "Q3": 0}

    def test_ruta_base(self):
        t, ruta = self.red.ruta("S1", "R1", self.libre)
        self.assertEqual(ruta, ["S1", "C1", "R1"])
        self.assertAlmostEqual(t, 2.0 / 30 * 60 + 1.0 / 40 * 60)       # 4.0 + 1.5

    def test_origen_igual_destino(self):
        self.assertEqual(self.red.ruta("S1", "S1", self.libre), (0.0, ["S1"]))

    def test_penalizacion_provoca_desvio(self):
        t, ruta = self.red.ruta("S1", "R2", {"Q1": 2, "Q2": 0, "Q3": 0})
        self.assertEqual(ruta, ["S1", "S2", "C2", "R2"])

    def test_tramo_cerrado_se_evita(self):
        r, t, ruta = self.red.refugio_mas_cercano("S1", ["R1", "R2", "R3"], {"Q1": 3, "Q2": 0, "Q3": 0})
        self.assertNotIn(("S1", "C1"), list(zip(ruta, ruta[1:])))
        self.assertEqual(r, "R2")

    def test_sector_aislado(self):
        r, t, ruta = self.red.refugio_mas_cercano("S1", ["R1", "R2", "R3"], {"Q1": 3, "Q2": 3, "Q3": 3})
        self.assertEqual((r, t, ruta), (None, float("inf"), None))
        self.assertEqual(self.red.ruta("S2", "R2", {"Q1": 3, "Q2": 3, "Q3": 3}), (float("inf"), None))

    def test_dijkstra_es_optimo_contra_fuerza_bruta(self):
        """Verifica contra enumeración exhaustiva de rutas simples."""
        niveles = {"Q1": 1, "Q2": 2, "Q3": 0}
        for origen in ("S1", "S4"):
            dist, _ = self.red.dijkstra(origen, niveles)
            for destino in ("R1", "R2", "R3"):
                mejor = float("inf")

                def dfs(u, visitados, acum):
                    nonlocal mejor
                    if u == destino:
                        mejor = min(mejor, acum)
                        return
                    for v, km, kmh, est in self.red.adj[u]:
                        if v not in visitados:
                            w = self.red._peso(km, kmh, est, niveles)
                            if w != float("inf"):
                                dfs(v, visitados | {v}, acum + w)
                dfs(origen, {origen}, 0.0)
                self.assertAlmostEqual(dist[destino], mejor, places=9)

    def test_tiempo_crece_con_el_nivel_de_alerta(self):
        tiempos = [self.red.ruta("S1", "C1", {"Q1": n, "Q2": 0, "Q3": 0})[0] for n in range(3)]
        self.assertAlmostEqual(tiempos[0], 4.0)          # directo: 2 km a 30 km/h
        self.assertAlmostEqual(tiempos[1], 5.0)          # directo con factor 1.25
        self.assertAlmostEqual(tiempos[2], 3.6 + 2.0 + 2.25)   # a nivel 2 conviene el desvío S1-S2-C2-C1
        self.assertTrue(tiempos[0] < tiempos[1] < tiempos[2])

    def test_errores(self):
        with self.assertRaises(ValueError):
            self.red.dijkstra("ZZ", self.libre)
        with self.assertRaises(ValueError):
            self.red.ruta("S1", "ZZ", self.libre)
        with self.assertRaises(ValueError):
            self.red.ruta("S1", "R1", {"Q2": 0, "Q3": 0})           # falta el nivel de Q1
        with self.assertRaises(ValueError):
            RedVial().agregar_tramo("a", "b", 0, 10)
        with self.assertRaises(ValueError):
            RedVial().agregar_tramo("a", "b", 1, -5)


class TestIntegracion(unittest.TestCase):
    def test_escenario_base_sin_ruido(self):
        sistema, reg = correr_escenario(p_error=0.0)
        self.assertEqual(reg[2]["estados"]["Q1"], "ALERTA")
        self.assertEqual(reg[3]["estados"]["Q1"], "EMERGENCIA")
        self.assertEqual(poset_eventos().validar_bitacora(sistema.eventos), [])
        self.assertEqual(sistema.lecturas_erradas, 0)
        self.assertEqual(sistema.correcciones, 0)

    def test_reproducible_con_semilla(self):
        a = correr_escenario(semilla=5)[1]
        b = correr_escenario(semilla=5)[1]
        self.assertEqual([r["estados"] for r in a], [r["estados"] for r in b])

    def test_plan_respeta_el_poset_de_prioridad(self):
        _, reg = correr_escenario(p_error=0.0)
        for r in reg:
            niveles_vuln = {p["sector"]: (p["nivel"], p["vulnerabilidad"]) for p in r["plan"]}
            pp = poset_prioridad(niveles_vuln)
            orden = [p["sector"] for p in r["plan"]]
            for (a, b) in pp.relacion:
                if a != b:
                    self.assertLess(orden.index(a), orden.index(b))

    def test_tormenta_extrema_aisla_sectores(self):
        _, reg = correr_escenario(p_error=0.0, lluvias=lluvias_tormenta_extrema())
        self.assertEqual(reg[0]["aislados"], ["S1", "S2", "S3"])
        self.assertEqual([p["sector"] for p in reg[0]["plan"]], ["S4"])

    def test_sin_lluvia_no_hay_alertas(self):
        _, reg = correr_escenario(p_error=0.0, lluvias=[{"Q1": 0, "Q2": 0, "Q3": 0}] * 5)
        self.assertTrue(all(r["plan"] == [] and r["aislados"] == [] for r in reg))
        self.assertTrue(all(set(r["estados"].values()) == {"NORMAL"} for r in reg))

    def test_hamming_reduce_lecturas_erradas_en_el_sistema(self):
        con = sin = tot = 0
        for semilla in range(150):
            s1, _ = correr_escenario(semilla=semilla, p_error=0.08, usar_hamming=True)
            s2, _ = correr_escenario(semilla=semilla, p_error=0.08, usar_hamming=False)
            con += s1.lecturas_erradas
            sin += s2.lecturas_erradas
            tot += s1.lecturas_totales
        self.assertLess(con, sin)
        self.assertEqual(tot, 150 * 12 * 3)


if __name__ == "__main__":
    unittest.main(verbosity=1)
