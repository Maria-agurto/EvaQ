# -*- coding: utf-8 -*-
"""
SAT-Huaico: Sistema de Alerta Temprana y Evacuación ante huaicos (modelo discreto).

Curso: Matemática Discreta (202SW0404) - UNMSM, E.P. de Ingeniería de Software.

Integra cinco técnicas del sílabo, conectadas entre sí:
  1. Composición de funciones   -> lluvia -> caudal -> riesgo -> símbolo de alerta
  2. Máquina de estado finito   -> nivel de alerta de cada estación (con histéresis)
  3. Teoría de codificación     -> Hamming(7,4) para la telemetría de los sensores
  4. Relaciones de orden        -> poset causal de eventos y poset de prioridad de evacuación
  5. Teoría de grafos           -> Dijkstra sobre una red vial cuyos tramos se cierran según la MEF

AVISO DE ALCANCE: es un modelo didáctico con datos simulados. No reemplaza
sistemas oficiales (SENAMHI, INDECI, IGP) ni constituye una herramienta de
decisión para emergencias reales.
"""
import heapq
import random
from dataclasses import dataclass
from functools import reduce

# =====================================================================
# 1. COMPOSICIÓN DE FUNCIONES:  (f ∘ g ∘ h)(i)
#    h: intensidad de lluvia -> caudal         (método racional)
#    g: caudal -> índice de riesgo             (caudal / capacidad del cauce)
#    f: índice de riesgo -> símbolo de alerta  (umbrales)
# =====================================================================
SIMBOLOS = ("R0", "R1", "R2", "R3")
UMBRALES_RIESGO = (0.40, 0.70, 1.00)  # R0: r<0.40 | R1: [0.40,0.70) | R2: [0.70,1.00) | R3: r>=1.00


@dataclass(frozen=True)
class Cuenca:
    """Parámetros (ilustrativos) de la cuenca de una quebrada."""
    nombre: str
    area_km2: float      # A
    coef_c: float        # C: coeficiente de escorrentía, 0 < C <= 1
    q_cap_m3s: float     # capacidad del cauce en m3/s

    def __post_init__(self):
        if self.area_km2 <= 0 or self.q_cap_m3s <= 0:
            raise ValueError("area_km2 y q_cap_m3s deben ser positivos")
        if not (0 < self.coef_c <= 1):
            raise ValueError("coef_c debe estar en (0, 1]")


def h_lluvia_a_caudal(i_mm_h, cuenca):
    """h: Método racional Q = 0.278 * C * i * A  (Q en m3/s, i en mm/h, A en km2)."""
    if i_mm_h < 0:
        raise ValueError("La intensidad de lluvia no puede ser negativa")
    return 0.278 * cuenca.coef_c * i_mm_h * cuenca.area_km2


def g_caudal_a_riesgo(q_m3s, cuenca):
    """g: índice de riesgo = caudal / capacidad del cauce (r >= 1 => el cauce desborda)."""
    return q_m3s / cuenca.q_cap_m3s


def f_riesgo_a_simbolo(r, umbrales=UMBRALES_RIESGO):
    """f: clasifica el riesgo en un símbolo de Σ. Convención: el umbral pertenece al nivel superior."""
    return SIMBOLOS[sum(1 for u in umbrales if r >= u)]


def componer(*funciones):
    """Composición formal: componer(f, g, h)(x) = f(g(h(x)))."""
    return lambda x: reduce(lambda acc, fn: fn(acc), reversed(funciones), x)


def funcion_riesgo(cuenca):
    """Devuelve la función compuesta (f ∘ g ∘ h) especializada a una cuenca."""
    return componer(
        f_riesgo_a_simbolo,
        lambda q: g_caudal_a_riesgo(q, cuenca),
        lambda i: h_lluvia_a_caudal(i, cuenca),
    )


def evaluar_riesgo(i_mm_h, cuenca):
    """Versión con pasos intermedios visibles: devuelve (caudal, riesgo, símbolo)."""
    q = h_lluvia_a_caudal(i_mm_h, cuenca)
    r = g_caudal_a_riesgo(q, cuenca)
    return q, r, f_riesgo_a_simbolo(r)


# =====================================================================
# 2. MÁQUINA DE ESTADO FINITO  M = (Q, Σ, δ, q0, F)
#    Escala de alerta con HISTÉRESIS: sube de inmediato, baja de a un
#    nivel y solo tras N lecturas bajas consecutivas. La histéresis se
#    codifica con estados *_BAJANDO_k para que Q siga siendo finito.
#    δ se genera completa (total): toda pareja (estado, símbolo) está definida.
# =====================================================================
NIVELES = ("NORMAL", "VIGILANCIA", "ALERTA", "EMERGENCIA")


class AutomataEstacion:
    def __init__(self, lecturas_para_bajar=2):
        if lecturas_para_bajar < 1:
            raise ValueError("lecturas_para_bajar debe ser >= 1")
        self.N = lecturas_para_bajar
        self._nivel = {}
        self._k = {}
        self.Q = self._construir_estados()
        self.Sigma = SIMBOLOS
        self.q0 = "NORMAL"
        self.F = frozenset(q for q in self.Q if self._nivel[q] == 3)  # estados que mantienen la emergencia
        self.delta = self._construir_delta()
        self.estado = self.q0
        self.historial = [self.q0]

    def _construir_estados(self):
        estados = []
        for L, nombre in enumerate(NIVELES):
            estados.append(nombre)
            self._nivel[nombre] = L
            self._k[nombre] = 0
            if L >= 1:
                for k in range(1, self.N):
                    q = f"{nombre}_BAJANDO_{k}"
                    estados.append(q)
                    self._nivel[q] = L
                    self._k[q] = k
        return tuple(estados)

    def _construir_delta(self):
        delta = {}
        for q in self.Q:
            L, k = self._nivel[q], self._k[q]
            for s, _ in enumerate(SIMBOLOS):
                if s > L:                       # lectura más alta: escala de inmediato
                    nxt = NIVELES[s]
                elif s == L:                    # lectura igual: se mantiene y reinicia la cuenta
                    nxt = NIVELES[L]
                else:                           # lectura más baja: cuenta hacia el descenso
                    nxt = (f"{NIVELES[L]}_BAJANDO_{k + 1}" if k + 1 < self.N
                           else NIVELES[L - 1])
                delta[(q, SIMBOLOS[s])] = nxt
        return delta

    # --- interfaz ---------------------------------------------------
    def nivel(self, estado=None):
        return self._nivel[self.estado if estado is None else estado]

    @property
    def nivel_actual(self):
        return self._nivel[self.estado]

    def procesar(self, simbolo):
        if simbolo not in self.Sigma:
            raise ValueError(f"Símbolo fuera del alfabeto Σ: {simbolo!r}")
        self.estado = self.delta[(self.estado, simbolo)]
        self.historial.append(self.estado)
        return self.estado

    def reiniciar(self):
        self.estado = self.q0
        self.historial = [self.q0]

    def acepta(self, cadena):
        """¿La cadena de símbolos lleva el autómata a un estado de F? (no modifica el estado actual)."""
        q = self.q0
        for s in cadena:
            if s not in self.Sigma:
                raise ValueError(f"Símbolo fuera del alfabeto Σ: {s!r}")
            q = self.delta[(q, s)]
        return q in self.F

    def es_total(self):
        return all((q, s) in self.delta and self.delta[(q, s)] in self.Q
                   for q in self.Q for s in self.Sigma)


# =====================================================================
# 3. TEORÍA DE CODIFICACIÓN: Hamming(7,4) + canal binario simétrico
# =====================================================================
PASO_MM_H = 5.0  # cuantización de la telemetría: 4 bits => 0..15 pasos de 5 mm/h (0 a 75 mm/h)


class HammingCodec:
    @staticmethod
    def _validar_bits(bits, n):
        if len(bits) != n or any(b not in (0, 1) for b in bits):
            raise ValueError(f"Se esperaban {n} bits (0/1), se recibió {bits!r}")

    @staticmethod
    def encode_nibble(data_bits):
        HammingCodec._validar_bits(data_bits, 4)
        d1, d2, d3, d4 = data_bits
        p1 = (d1 + d2 + d4) % 2
        p2 = (d1 + d3 + d4) % 2
        p3 = (d2 + d3 + d4) % 2
        return [p1, p2, d1, p3, d2, d3, d4]

    @staticmethod
    def decode_and_correct(code_bits):
        HammingCodec._validar_bits(code_bits, 7)
        c1, c2, c3, c4, c5, c6, c7 = code_bits
        s1 = (c1 + c3 + c5 + c7) % 2
        s2 = (c2 + c3 + c6 + c7) % 2
        s3 = (c4 + c5 + c6 + c7) % 2
        sindrome = s1 + 2 * s2 + 4 * s3
        corregido = list(code_bits)
        if sindrome != 0:
            corregido[sindrome - 1] ^= 1
        return [corregido[2], corregido[4], corregido[5], corregido[6]], sindrome

    @staticmethod
    def valor_a_bits(v):
        if not (0 <= v <= 15):
            raise ValueError("El valor debe estar entre 0 y 15")
        return [(v >> 3) & 1, (v >> 2) & 1, (v >> 1) & 1, v & 1]

    @staticmethod
    def bits_a_valor(bits):
        return bits[0] * 8 + bits[1] * 4 + bits[2] * 2 + bits[3]

    @staticmethod
    def distancia_hamming(x, y):
        if len(x) != len(y):
            raise ValueError("Las palabras deben tener la misma longitud")
        return sum(a != b for a, b in zip(x, y))

    @classmethod
    def palabras_codigo(cls):
        return [cls.encode_nibble(cls.valor_a_bits(v)) for v in range(16)]

    @classmethod
    def distancia_minima(cls):
        pc = cls.palabras_codigo()
        return min(cls.distancia_hamming(pc[i], pc[j])
                   for i in range(len(pc)) for j in range(i + 1, len(pc)))

    @classmethod
    def capacidad_correctora(cls):
        return (cls.distancia_minima() - 1) // 2   # t = floor((d_min - 1) / 2)

    @classmethod
    def capacidad_deteccion(cls):
        return cls.distancia_minima() - 1


def canal_bsc(bits, p, rng):
    """Canal binario simétrico: cada bit se invierte con probabilidad p."""
    if not (0 <= p <= 1):
        raise ValueError("p debe estar en [0, 1]")
    return [b ^ (1 if rng.random() < p else 0) for b in bits]


def prob_error_palabra_sin_codigo(p):
    """P(al menos 1 de 4 bits errado)."""
    return 1 - (1 - p) ** 4


def prob_error_palabra_hamming(p):
    """P(≥2 errores en 7 bits). Exacta: Hamming(7,4) es un código perfecto."""
    return 1 - ((1 - p) ** 7 + 7 * p * (1 - p) ** 6)


def simular_canal(p, n_palabras, rng):
    """Monte Carlo: tasa de palabra errada con y sin Hamming."""
    err_sin = err_con = 0
    for _ in range(n_palabras):
        v = rng.randrange(16)
        bits = HammingCodec.valor_a_bits(v)
        if HammingCodec.bits_a_valor(canal_bsc(bits, p, rng)) != v:
            err_sin += 1
        rec, _ = HammingCodec.decode_and_correct(canal_bsc(HammingCodec.encode_nibble(bits), p, rng))
        if HammingCodec.bits_a_valor(rec) != v:
            err_con += 1
    return err_sin / n_palabras, err_con / n_palabras


def transmitir_lectura(i_mm_h, p, rng, usar_hamming=True):
    """Telemetría de un pluviómetro: cuantiza, (codifica,) pasa por el canal y reconstruye.
    Devuelve (i_estimada_mm_h, hubo_correccion)."""
    if i_mm_h < 0:
        raise ValueError("La intensidad no puede ser negativa")
    v = min(15, int(i_mm_h / PASO_MM_H + 0.5))
    bits = HammingCodec.valor_a_bits(v)
    if usar_hamming:
        rec, sindrome = HammingCodec.decode_and_correct(canal_bsc(HammingCodec.encode_nibble(bits), p, rng))
        return HammingCodec.bits_a_valor(rec) * PASO_MM_H, sindrome != 0
    return HammingCodec.bits_a_valor(canal_bsc(bits, p, rng)) * PASO_MM_H, False


# =====================================================================
# 4. RELACIONES DE ORDEN PARCIAL: poset, Hasse, extensión lineal
# =====================================================================
class PosetCausal:
    """Conjunto parcialmente ordenado (E, ⪯). a ≺ b: "a ocurre antes que b" / "a tiene prioridad sobre b"."""

    def __init__(self, elementos):
        self.E = list(elementos)
        if len(set(self.E)) != len(self.E):
            raise ValueError("Hay elementos repetidos")
        self.relacion = {(e, e) for e in self.E}    # reflexividad por construcción

    def agregar_precedencia(self, a, b):
        if a not in self.E or b not in self.E:
            raise ValueError(f"Elemento no registrado: {a!r} o {b!r}")
        if a == b:
            return
        if (b, a) in self.relacion:
            raise ValueError(f"{a!r} ≺ {b!r} crearía un ciclo: violaría la antisimetría")
        self.relacion.add((a, b))
        self._cierre_transitivo()

    def _cierre_transitivo(self):
        """Algoritmo de Warshall sobre la relación."""
        for k in self.E:
            for i in self.E:
                if (i, k) in self.relacion:
                    for j in self.E:
                        if (k, j) in self.relacion:
                            self.relacion.add((i, j))

    # --- verificación explícita de las tres propiedades --------------
    def es_reflexiva(self):
        return all((e, e) in self.relacion for e in self.E)

    def es_antisimetrica(self):
        return all(a == b or (b, a) not in self.relacion for (a, b) in self.relacion)

    def es_transitiva(self):
        return all((a, d) in self.relacion
                   for (a, b) in self.relacion for (c, d) in self.relacion if b == c)

    def es_orden_parcial_valido(self):
        return self.es_reflexiva() and self.es_antisimetrica() and self.es_transitiva()

    # --- consultas ------------------------------------------------------
    def precede(self, a, b):
        return a != b and (a, b) in self.relacion

    def comparables(self, a, b):
        return (a, b) in self.relacion or (b, a) in self.relacion

    def pares_incomparables(self):
        return [(a, b) for i, a in enumerate(self.E) for b in self.E[i + 1:] if not self.comparables(a, b)]

    def relacion_cobertura(self):
        """Aristas del Diagrama de Hasse: a ≺ b sin ningún c con a ≺ c ≺ b."""
        cubre = []
        for (a, b) in self.relacion:
            if a == b:
                continue
            if not any(self.precede(a, c) and self.precede(c, b) for c in self.E):
                cubre.append((a, b))
        return sorted(cubre)

    def minimales(self):
        return [e for e in self.E if not any(self.precede(x, e) for x in self.E)]

    def maximales(self):
        return [e for e in self.E if not any(self.precede(e, x) for x in self.E)]

    def extension_lineal(self, clave=None):
        """Ordenamiento topológico: orden total compatible con ⪯. `clave` desempata entre incomparables."""
        clave = clave or (lambda e: self.E.index(e))
        restantes, orden = list(self.E), []
        while restantes:
            disponibles = [e for e in restantes
                           if not any(self.precede(x, e) for x in restantes)]
            siguiente = min(disponibles, key=clave)
            orden.append(siguiente)
            restantes.remove(siguiente)
        return orden

    def validar_bitacora(self, bitacora):
        """bitacora: {evento: tiempo}. Devuelve las violaciones (a, b, t_a, t_b) donde a ≺ b pero t_a > t_b."""
        for e in bitacora:
            if e not in self.E:
                raise ValueError(f"Evento desconocido en la bitácora: {e!r}")
        return [(a, b, bitacora[a], bitacora[b])
                for (a, b) in sorted(self.relacion)
                if a != b and a in bitacora and b in bitacora and bitacora[a] > bitacora[b]]


def poset_eventos():
    """Poset causal del problema: cadena física + cadena institucional + rama de cierre de vías."""
    p = PosetCausal(["lluvia_intensa", "escorrentia_alta", "quebrada_activa", "huaico", "via_obstruida",
                     "deteccion", "alerta_emitida", "evacuacion_iniciada", "llegada_refugio",
                     "cierre_preventivo_tramo", "replanificacion_ruta"])
    cadena_fisica = ["lluvia_intensa", "escorrentia_alta", "quebrada_activa", "huaico", "via_obstruida"]
    cadena_institucional = ["lluvia_intensa", "deteccion", "alerta_emitida", "evacuacion_iniciada", "llegada_refugio"]
    rama_cierre = ["alerta_emitida", "cierre_preventivo_tramo", "replanificacion_ruta"]
    for cadena in (cadena_fisica, cadena_institucional, rama_cierre):
        for a, b in zip(cadena, cadena[1:]):
            p.agregar_precedencia(a, b)
    return p


def poset_prioridad(sectores):
    """sectores: {nombre: (nivel_alerta, vulnerabilidad)}. a ≺ b ("a se evacúa antes") si a domina a b
    en ambas coordenadas y sus pares difieren (orden producto, estricto). Es un orden PARCIAL:
    un sector con más riesgo y otro con más vulnerabilidad son incomparables."""
    p = PosetCausal(list(sectores))
    for a, (na, va) in sectores.items():
        for b, (nb, vb) in sectores.items():
            if a != b and na >= nb and va >= vb and (na, va) != (nb, vb):
                p.agregar_precedencia(a, b)
    return p


# =====================================================================
# 5. TEORÍA DE GRAFOS: red vial con pesos dinámicos + Dijkstra
# =====================================================================
FACTOR_TIEMPO = {0: 1.0, 1: 1.25, 2: 2.0}   # nivel 3 (EMERGENCIA) => tramo cerrado


class RedVial:
    def __init__(self):
        self.nodos = set()
        self.adj = {}

    def agregar_tramo(self, u, v, dist_km, vel_kmh, estacion=None):
        if dist_km <= 0 or vel_kmh <= 0:
            raise ValueError("dist_km y vel_kmh deben ser positivos")
        for a, b in ((u, v), (v, u)):
            self.nodos.add(a)
            self.adj.setdefault(a, []).append((b, dist_km, vel_kmh, estacion))

    @staticmethod
    def _peso(dist_km, vel_kmh, estacion, niveles):
        if estacion is None:
            return dist_km / vel_kmh * 60.0
        if estacion not in niveles:
            raise ValueError(f"No hay nivel de alerta para la estación {estacion!r}")
        nivel = niveles[estacion]
        if nivel >= 3:
            return float("inf")                      # tramo cerrado
        return dist_km / vel_kmh * 60.0 * FACTOR_TIEMPO[nivel]

    def dijkstra(self, origen, niveles):
        if origen not in self.nodos:
            raise ValueError(f"Nodo desconocido: {origen!r}")
        dist = {n: float("inf") for n in self.nodos}
        dist[origen] = 0.0
        padre = {}
        pq = [(0.0, origen)]
        while pq:
            d, u = heapq.heappop(pq)
            if d > dist[u]:
                continue
            for v, km, kmh, est in self.adj[u]:
                w = self._peso(km, kmh, est, niveles)
                if w != float("inf") and d + w < dist[v]:
                    dist[v] = d + w
                    padre[v] = u
                    heapq.heappush(pq, (dist[v], v))
        return dist, padre

    @staticmethod
    def _reconstruir(padre, origen, destino):
        ruta, actual = [destino], destino
        while actual != origen:
            actual = padre[actual]
            ruta.append(actual)
        return ruta[::-1]

    def ruta(self, origen, destino, niveles):
        """(tiempo_min, ruta) o (inf, None) si el destino es inalcanzable."""
        dist, padre = self.dijkstra(origen, niveles)
        if destino not in dist:
            raise ValueError(f"Nodo desconocido: {destino!r}")
        if dist[destino] == float("inf"):
            return float("inf"), None
        return dist[destino], self._reconstruir(padre, origen, destino)

    def refugio_mas_cercano(self, origen, refugios, niveles):
        dist, padre = self.dijkstra(origen, niveles)
        alcanzables = [(dist[r], r) for r in refugios if dist[r] != float("inf")]
        if not alcanzables:
            return None, float("inf"), None
        t, r = min(alcanzables)
        return r, t, self._reconstruir(padre, origen, r)


# =====================================================================
# INTEGRACIÓN: el sistema completo
# =====================================================================
class SistemaAlertaHuaicos:
    def __init__(self, red, cuencas, sectores, refugios, rng,
                 lecturas_para_bajar=2, nivel_evacuacion=2, usar_hamming=True):
        """cuencas: {estacion: Cuenca}; sectores: {sector: {"estacion": id, "vulnerabilidad": 1..3}}"""
        self.red, self.cuencas, self.sectores, self.refugios = red, cuencas, sectores, refugios
        self.rng, self.usar_hamming, self.nivel_evacuacion = rng, usar_hamming, nivel_evacuacion
        self.estaciones = {e: AutomataEstacion(lecturas_para_bajar) for e in cuencas}
        self.eventos = {}            # bitácora: evento -> primer instante (min)
        self.correcciones = 0
        self.lecturas_erradas = 0    # lecturas cuyo valor estimado difiere del cuantizado
        self.lecturas_totales = 0

    def niveles(self):
        return {e: a.nivel_actual for e, a in self.estaciones.items()}

    def _anotar(self, evento, t):
        self.eventos.setdefault(evento, t)

    def planificar_evacuacion(self):
        niveles = self.niveles()
        a_evacuar = {s: (niveles[d["estacion"]], d["vulnerabilidad"])
                     for s, d in self.sectores.items() if niveles[d["estacion"]] >= self.nivel_evacuacion}
        rutas, aislados = {}, []
        for s in a_evacuar:
            refugio, t, ruta = self.red.refugio_mas_cercano(s, self.refugios, niveles)
            if refugio is None:
                aislados.append(s)
            else:
                rutas[s] = (refugio, t, ruta)
        poset = poset_prioridad({s: a_evacuar[s] for s in rutas})
        orden = poset.extension_lineal(clave=lambda s: -rutas[s][1])   # desempate: ruta más larga sale primero
        plan = [{"orden": k + 1, "sector": s, "nivel": a_evacuar[s][0], "vulnerabilidad": a_evacuar[s][1],
                 "refugio": rutas[s][0], "tiempo_min": rutas[s][1], "ruta": rutas[s][2]}
                for k, s in enumerate(orden)]
        return plan, aislados

    def paso(self, t_min, lluvia_real, p_error):
        """Un ciclo: telemetría -> riesgo -> MEF -> cierre de tramos -> plan de evacuación."""
        simbolos, riesgo_real = {}, {}
        for est, cuenca in self.cuencas.items():
            i_real = lluvia_real[est]
            _, r_real, _ = evaluar_riesgo(i_real, cuenca)
            riesgo_real[est] = r_real
            i_est, corr = transmitir_lectura(i_real, p_error, self.rng, self.usar_hamming)
            self.correcciones += int(corr)
            self.lecturas_totales += 1
            if i_est != min(15, int(i_real / PASO_MM_H + 0.5)) * PASO_MM_H:
                self.lecturas_erradas += 1
            _, _, sim = evaluar_riesgo(i_est, cuenca)
            simbolos[est] = sim
            self.estaciones[est].procesar(sim)
        niveles = self.niveles()

        # Bitácora de eventos (primer instante de cada uno)
        if max(riesgo_real.values()) >= UMBRALES_RIESGO[0]:
            self._anotar("lluvia_intensa", t_min)
        if max(riesgo_real.values()) >= UMBRALES_RIESGO[1]:
            self._anotar("escorrentia_alta", t_min)
        if max(riesgo_real.values()) >= UMBRALES_RIESGO[2]:
            self._anotar("quebrada_activa", t_min)
        if max(niveles.values()) >= 1:
            self._anotar("deteccion", t_min)
        plan, aislados = [], []
        if max(niveles.values()) >= 2:
            self._anotar("alerta_emitida", t_min)
            plan, aislados = self.planificar_evacuacion()
            if plan:
                self._anotar("evacuacion_iniciada", t_min)
                self._anotar("llegada_refugio", t_min + min(p["tiempo_min"] for p in plan))
        if max(niveles.values()) >= 3:
            self._anotar("cierre_preventivo_tramo", t_min)
            self._anotar("replanificacion_ruta", t_min)
        return {"t": t_min, "lluvia_real": dict(lluvia_real), "riesgo_real": riesgo_real,
                "simbolos": simbolos, "estados": {e: a.estado for e, a in self.estaciones.items()},
                "niveles": niveles, "plan": plan, "aislados": aislados}


# =====================================================================
# ESCENARIO DE DEMOSTRACIÓN (datos sintéticos, ilustrativos)
# =====================================================================
def construir_escenario():
    cuencas = {
        "Q1": Cuenca("Quebrada Alta", 2.5, 0.80, 22.0),
        "Q2": Cuenca("Quebrada Media", 4.0, 0.70, 40.0),
        "Q3": Cuenca("Quebrada Baja", 1.8, 0.75, 25.0),
    }
    red = RedVial()
    for u, v, km, kmh, est in [
        ("S1", "C1", 2.0, 30, "Q1"), ("S1", "S2", 1.2, 20, None), ("C1", "R1", 1.0, 40, None),
        ("C1", "C2", 1.5, 40, None), ("S2", "C2", 1.0, 30, "Q2"), ("S2", "S3", 1.0, 20, None),
        ("C2", "R2", 1.2, 40, None), ("C2", "C3", 1.5, 40, None), ("S3", "C3", 1.0, 30, "Q3"),
        ("C3", "R3", 1.0, 40, None), ("S4", "C2", 1.0, 30, None), ("S4", "C3", 1.8, 25, "Q3"),
    ]:
        red.agregar_tramo(u, v, km, kmh, est)
    sectores = {
        "S1": {"estacion": "Q1", "vulnerabilidad": 2},
        "S2": {"estacion": "Q2", "vulnerabilidad": 3},
        "S3": {"estacion": "Q3", "vulnerabilidad": 1},
        "S4": {"estacion": "Q3", "vulnerabilidad": 3},
    }
    refugios = ["R1", "R2", "R3"]
    lluvias = [  # mm/h reales por estación, un paso cada 10 minutos
        {"Q1": 5, "Q2": 5, "Q3": 5}, {"Q1": 15, "Q2": 10, "Q3": 10},
        {"Q1": 30, "Q2": 25, "Q3": 20}, {"Q1": 45, "Q2": 35, "Q3": 30},
        {"Q1": 55, "Q2": 45, "Q3": 35}, {"Q1": 60, "Q2": 50, "Q3": 40},
        {"Q1": 40, "Q2": 35, "Q3": 30}, {"Q1": 20, "Q2": 20, "Q3": 15},
        {"Q1": 10, "Q2": 10, "Q3": 10}, {"Q1": 5, "Q2": 5, "Q3": 5},
        {"Q1": 5, "Q2": 5, "Q3": 5}, {"Q1": 5, "Q2": 5, "Q3": 5},
    ]
    return red, cuencas, sectores, refugios, lluvias


def lluvias_tormenta_extrema(pasos=4):
    """Escenario límite: las tres quebradas reciben 70 mm/h sostenidos."""
    return [{"Q1": 70, "Q2": 70, "Q3": 70} for _ in range(pasos)]


def correr_escenario(semilla=2026, p_error=0.05, usar_hamming=True, verbose=False, lluvias=None):
    red, cuencas, sectores, refugios, lluvias_base = construir_escenario()
    lluvias = lluvias_base if lluvias is None else lluvias
    sistema = SistemaAlertaHuaicos(red, cuencas, sectores, refugios, random.Random(semilla),
                                   usar_hamming=usar_hamming)
    registros = []
    for k, lluvia in enumerate(lluvias):
        reg = sistema.paso(10 * k, lluvia, p_error)
        registros.append(reg)
        if verbose:
            print(f"t={reg['t']:>3} min | lluvia={reg['lluvia_real']} | símbolos={reg['simbolos']}")
            print(f"         estados={reg['estados']}")
            for p in reg["plan"]:
                print(f"         evacuar #{p['orden']}: {p['sector']} -> {p['refugio']} "
                      f"({p['tiempo_min']:.1f} min) ruta={p['ruta']}")
            if reg["aislados"]:
                print(f"         SECTORES AISLADOS (sin ruta): {reg['aislados']}")
    return sistema, registros


if __name__ == "__main__":
    print("=== SAT-HUAICO: Sistema de Alerta Temprana y Evacuación (modelo discreto) ===\n")

    print("[1] COMPOSICIÓN DE FUNCIONES  (f ∘ g ∘ h)(i)")
    q1 = Cuenca("Quebrada Alta", 2.5, 0.80, 22.0)
    for i in (10, 20, 30, 40, 55):
        q, r, s = evaluar_riesgo(i, q1)
        print(f"    i={i:>2} mm/h -> Q={q:6.2f} m3/s -> r={r:5.2f} -> {s}")

    print("\n[2] AUTÓMATA FINITO: histéresis (R3, R0, R0, R0, R0, R0, R0)")
    a = AutomataEstacion()
    for s in ("R3", "R0", "R0", "R0", "R0", "R0", "R0"):
        a.procesar(s)
    print("    historial:", " -> ".join(a.historial))
    print(f"    |Q|={len(a.Q)} estados, |Σ|={len(a.Sigma)} símbolos, δ total: {a.es_total()}")

    print("\n[3] HAMMING(7,4): distancia mínima y capacidad")
    print(f"    d_min={HammingCodec.distancia_minima()}, corrige t={HammingCodec.capacidad_correctora()} "
          f"error(es), detecta {HammingCodec.capacidad_deteccion()}")
    sin, con = simular_canal(0.05, 20000, random.Random(7))
    print(f"    p=0.05 -> palabra errada sin código: {sin:.4f} (teórico {prob_error_palabra_sin_codigo(0.05):.4f}) | "
          f"con Hamming: {con:.4f} (teórico {prob_error_palabra_hamming(0.05):.4f})")

    print("\n[4] POSET CAUSAL DE EVENTOS")
    pe = poset_eventos()
    print(f"    orden parcial válido: {pe.es_orden_parcial_valido()} | |E|={len(pe.E)} | "
          f"aristas de Hasse: {len(pe.relacion_cobertura())} | pares incomparables: {len(pe.pares_incomparables())}")

    print("\n[5] SIMULACIÓN INTEGRADA (p_error=0.05, con Hamming)\n")
    sistema, registros = correr_escenario(verbose=True)
    print("\n    Bitácora:", sistema.eventos)
    print("    Violaciones de causalidad:", pe.validar_bitacora(sistema.eventos) or "ninguna")

    print("\n[6] ESCENARIO LÍMITE: tormenta extrema (70 mm/h en las 3 quebradas)\n")
    _, reg_ext = correr_escenario(p_error=0.0, lluvias=lluvias_tormenta_extrema(), verbose=True)
