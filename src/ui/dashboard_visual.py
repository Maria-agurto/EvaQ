# -*- coding: utf-8 -*-
"""
EvaQ - Panel interactivo de alerta temprana y evacuación ante huaicos (PySide6 + Matplotlib).
Solo importa la lógica desde sat_huaicos.py sin modificarla.

Instalación de dependencia (una sola vez):
    pip install PySide6 matplotlib numpy

Ejecución (desde la raíz del repositorio):
    python src/ui/dashboard_visual.py
"""
import os
import random
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

import numpy as np  # noqa: E402
from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg  # noqa: E402
from matplotlib.figure import Figure  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402
from matplotlib.patches import Patch  # noqa: E402

from PySide6.QtCore import Qt, QTimer  # noqa: E402
from PySide6.QtGui import QFont  # noqa: E402
from PySide6.QtWidgets import (  # noqa: E402
    QApplication, QCheckBox, QFrame, QHBoxLayout, QLabel, QMainWindow,
    QPlainTextEdit, QPushButton, QScrollArea, QSizePolicy, QSlider,
    QStatusBar, QTabWidget, QVBoxLayout, QWidget,
)

from sat_huaicos import (  # noqa: E402
    NIVELES, SistemaAlertaHuaicos, construir_escenario, f_riesgo_a_simbolo,
    lluvias_tormenta_extrema, poset_eventos, prob_error_palabra_hamming,
    prob_error_palabra_sin_codigo,
)

# ------------------------------------------------------------------ paleta y constantes
BG = "#ffffff"
SURFACE = "#f8fafc"
BORDER = "#e2e8f0"
FG = "#0f172a"
MUTED = "#64748b"
PRIMARY = "#1d4ed8"
DANGER = "#dc2626"
ACCENT = "#8b1e24"

NIV_COL = {0: "#16a34a", 1: "#ca8a04", 2: "#ea580c", 3: "#dc2626"}
RUTA_COL = "#1d4ed8"
Q_COL = {"Q1": "#b91c1c", "Q2": "#1d4ed8", "Q3": "#0f766e"}
NOMBRES = {
    "Q1": "Qda. Alta",
    "Q2": "Qda. Media",
    "Q3": "Qda. Baja",
}
XY = {
    "S1": (0, 2), "C1": (3, 2), "R1": (3, 3.8), "C2": (6, 2), "R2": (6, 3.8),
    "C3": (9, 2), "R3": (9, 3.8), "S2": (3, 0.2), "S3": (8.6, -1.4), "S4": (6.8, 0.5),
}
HASSE_POS = {
    "lluvia_intensa": (0, 0), "escorrentia_alta": (-2.3, 1), "deteccion": (2.0, 1),
    "quebrada_activa": (-2.3, 2), "alerta_emitida": (2.0, 2), "huaico": (-2.3, 3),
    "evacuacion_iniciada": (0.9, 3), "cierre_preventivo_tramo": (3.4, 3),
    "via_obstruida": (-2.3, 4), "llegada_refugio": (0.9, 4), "replanificacion_ruta": (3.4, 4),
}
HASSE_ETQ = {
    "lluvia_intensa": "lluvia\nintensa", "escorrentia_alta": "escorrentía\nalta",
    "quebrada_activa": "quebrada\nactiva", "huaico": "huaico",
    "via_obstruida": "vía\nobstruida", "deteccion": "detección",
    "alerta_emitida": "alerta\nemitida", "evacuacion_iniciada": "evacuación\niniciada",
    "llegada_refugio": "llegada\na refugio",
    "cierre_preventivo_tramo": "cierre\npreventivo\nde tramo",
    "replanificacion_ruta": "replanificación\nde ruta",
}
PASO_MIN = 10
INTERVALO_MS = 900

QSS = """
QMainWindow, QWidget#root {
    background-color: #ffffff;
    color: #0f172a;
    font-family: "Segoe UI", sans-serif;
}
QFrame#toolbar {
    background-color: #f8fafc;
    border: 1px solid #e2e8f0;
    border-radius: 10px;
}
QFrame#card {
    background-color: #ffffff;
    border: 1px solid #e2e8f0;
    border-radius: 10px;
}
QFrame#subrow {
    background-color: #f8fafc;
    border: 1px solid #f1f5f9;
    border-radius: 8px;
}
QLabel#sectionTitle {
    color: #64748b;
    font-size: 11px;
    font-weight: 700;
    letter-spacing: 0.5px;
}
QPushButton#btnPrimary {
    background-color: #1d4ed8;
    color: #ffffff;
    border: none;
    border-radius: 8px;
    padding: 7px 14px;
    font-weight: 600;
    font-size: 12px;
}
QPushButton#btnPrimary:hover { background-color: #1e40af; }
QPushButton#btnPrimary:pressed { background-color: #1e3a8a; }

QPushButton#btnSecondary {
    background-color: #ffffff;
    color: #0f172a;
    border: 1px solid #cbd5e1;
    border-radius: 8px;
    padding: 7px 13px;
    font-weight: 500;
    font-size: 12px;
}
QPushButton#btnSecondary:hover { background-color: #f1f5f9; }

QPushButton#btnDanger {
    background-color: #dc2626;
    color: #ffffff;
    border: none;
    border-radius: 8px;
    padding: 7px 14px;
    font-weight: 600;
    font-size: 12px;
}
QPushButton#btnDanger:hover { background-color: #b91c1c; }

QCheckBox {
    color: #0f172a;
    font-size: 12px;
    font-weight: 600;
    spacing: 6px;
}
QCheckBox::indicator {
    width: 16px;
    height: 16px;
    border-radius: 4px;
    border: 1px solid #94a3b8;
    background-color: #ffffff;
}
QCheckBox::indicator:checked {
    background-color: #1d4ed8;
    border-color: #1d4ed8;
}

QLabel#timePill {
    background-color: #dbeafe;
    color: #1d4ed8;
    border-radius: 14px;
    padding: 5px 14px;
    font-family: "Consolas", monospace;
    font-size: 13px;
    font-weight: 700;
}

QTabWidget::pane {
    border: none;
    background-color: #ffffff;
    margin-top: 6px;
}
QTabBar::tab {
    background-color: #f1f5f9;
    color: #475569;
    border: none;
    border-radius: 14px;
    padding: 6px 14px;
    margin-right: 6px;
    font-size: 12px;
    font-weight: 600;
}
QTabBar::tab:hover {
    background-color: #e2e8f0;
    color: #0f172a;
}
QTabBar::tab:selected {
    background-color: #1d4ed8;
    color: #ffffff;
}

QPlainTextEdit#logBox {
    background-color: #f8fafc;
    color: #0f172a;
    border: 1px solid #e2e8f0;
    border-radius: 8px;
    padding: 6px;
    font-family: "Consolas", monospace;
    font-size: 11px;
}

QStatusBar {
    background-color: #f8fafc;
    color: #475569;
    border-top: 1px solid #e2e8f0;
    font-size: 11px;
}
"""


def slider_qss(color):
    return f"""
    QSlider::groove:horizontal {{
        height: 6px;
        background: #e2e8f0;
        border-radius: 3px;
    }}
    QSlider::sub-page:horizontal {{
        background: {color};
        border-radius: 3px;
    }}
    QSlider::handle:horizontal {{
        background: {color};
        border: 2px solid #ffffff;
        width: 14px;
        height: 14px;
        margin: -5px 0;
        border-radius: 8px;
    }}
    """


def estilo_ejes(ax):
    ax.set_facecolor(BG)
    for s in ax.spines.values():
        s.set_color("#cbd5e1")
    ax.tick_params(colors=MUTED, labelsize=8)
    ax.xaxis.label.set_color(FG)
    ax.yaxis.label.set_color(FG)
    ax.title.set_color(FG)
    ax.grid(True, color="#e2e8f0", linestyle="--", linewidth=0.7)


class EvaQWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("EvaQ - Sistema de Alerta Temprana y Evacuación ante Huaicos")
        self.resize(1340, 820)
        self.setMinimumSize(1120, 700)

        red, cuencas, sectores, refugios, lluvias_base = construir_escenario()
        self.red, self.cuencas, self.sectores, self.refugios = red, cuencas, sectores, refugios
        self.perfiles = {"base": lluvias_base, "extrema": lluvias_tormenta_extrema(4)}
        self.tramos, vistos = [], set()
        for u, lst in red.adj.items():
            for v, km, kmh, est in lst:
                if (v, u) not in vistos:
                    vistos.add((u, v))
                    self.tramos.append((u, v, est))
        self.poset = poset_eventos()

        self._playing = False
        self._perfil = []
        self._idx = 0
        self._timer = QTimer(self)
        self._timer.timeout.connect(self._tick)

        self._reiniciar_estado()
        self._build_ui()
        self._refrescar(None)

    def _reiniciar_estado(self):
        self.sistema = SistemaAlertaHuaicos(
            self.red, self.cuencas, self.sectores, self.refugios, random.Random(2026)
        )
        self.t = 0
        self.ultimo = None
        self.hist = {
            "t": [],
            "lluvia": {e: [] for e in self.cuencas},
            "niv": {e: [] for e in self.cuencas},
            "corrupta": [],
        }

    # ------------------------------------------------------------ construcción UI
    def _build_ui(self):
        root = QWidget(self)
        root.setObjectName("root")
        self.setCentralWidget(root)

        main_lay = QVBoxLayout(root)
        main_lay.setContentsMargins(16, 12, 16, 10)
        main_lay.setSpacing(10)

        # 1. Encabezado
        hdr = QHBoxLayout()
        hdr.setSpacing(10)
        lbl_logo = QLabel("EvaQ")
        lbl_logo.setStyleSheet(f"color: {ACCENT}; font-size: 24px; font-weight: 800;")
        lbl_sub = QLabel("|  Sistema de Alerta Temprana y Evacuación ante Huaicos")
        lbl_sub.setStyleSheet(f"color: {FG}; font-size: 14px; font-weight: 600;")
        hdr.addWidget(lbl_logo)
        hdr.addWidget(lbl_sub)
        hdr.addStretch()
        main_lay.addLayout(hdr)

        # 2. Barra de herramientas
        tb = QFrame()
        tb.setObjectName("toolbar")
        tb_lay = QHBoxLayout(tb)
        tb_lay.setContentsMargins(12, 8, 12, 8)
        tb_lay.setSpacing(8)

        btn_step = QPushButton("▶  Avanzar +10 min")
        btn_step.setObjectName("btnPrimary")
        btn_step.clicked.connect(self._avanzar)
        tb_lay.addWidget(btn_step)

        self.btn_base = QPushButton("Tormenta base")
        self.btn_base.setObjectName("btnSecondary")
        self.btn_base.clicked.connect(lambda: self._toggle_play("base"))
        tb_lay.addWidget(self.btn_base)

        self.btn_ext = QPushButton("Tormenta extrema")
        self.btn_ext.setObjectName("btnDanger")
        self.btn_ext.clicked.connect(lambda: self._toggle_play("extrema"))
        tb_lay.addWidget(self.btn_ext)

        btn_reset = QPushButton("↻  Reiniciar")
        btn_reset.setObjectName("btnSecondary")
        btn_reset.clicked.connect(self._reiniciar)
        tb_lay.addWidget(btn_reset)

        sep = QFrame()
        sep.setFrameShape(QFrame.Shape.VLine)
        sep.setStyleSheet("color: #cbd5e1;")
        tb_lay.addWidget(sep)

        self.chk_hamming = QCheckBox("Usar Hamming(7,4)")
        self.chk_hamming.setChecked(True)
        self.chk_hamming.stateChanged.connect(self._dibujar_hamming)
        tb_lay.addWidget(self.chk_hamming)

        lbl_p_txt = QLabel("Ruido p:")
        lbl_p_txt.setStyleSheet(f"color: {MUTED}; font-size: 12px; margin-left: 8px;")
        tb_lay.addWidget(lbl_p_txt)

        self.sl_p = QSlider(Qt.Orientation.Horizontal)
        self.sl_p.setRange(0, 200)
        self.sl_p.setValue(50)
        self.sl_p.setFixedWidth(110)
        self.sl_p.setStyleSheet(slider_qss(PRIMARY))
        self.sl_p.valueChanged.connect(self._on_p)
        tb_lay.addWidget(self.sl_p)

        self.lbl_p = QLabel("0.050")
        self.lbl_p.setStyleSheet("font-family: Consolas; font-size: 12px; font-weight: 700; min-width: 42px;")
        tb_lay.addWidget(self.lbl_p)

        tb_lay.addStretch()

        self.lbl_tiempo = QLabel("t = 0 min")
        self.lbl_tiempo.setObjectName("timePill")
        tb_lay.addWidget(self.lbl_tiempo)

        main_lay.addWidget(tb)

        # 3. Cuerpo principal (62% izquierda / 38% derecha)
        body = QHBoxLayout()
        body.setSpacing(12)

        # Columna izquierda: pestañas con gráficos
        left_card = QFrame()
        left_card.setObjectName("card")
        left_lay = QVBoxLayout(left_card)
        left_lay.setContentsMargins(12, 10, 12, 10)

        self.tabs = QTabWidget()
        self.fig, self.cv = {}, {}
        for nombre in ("Red vial y rutas", "Evolución de alerta", "Curva Hamming(7,4)", "Poset causal"):
            page = QWidget()
            p_lay = QVBoxLayout(page)
            p_lay.setContentsMargins(0, 0, 0, 0)
            fig = Figure(figsize=(7.2, 5.0), dpi=100, facecolor=BG)
            cv = FigureCanvasQTAgg(fig)
            cv.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
            p_lay.addWidget(cv)
            self.tabs.addTab(page, nombre)
            self.fig[nombre], self.cv[nombre] = fig, cv

        left_lay.addWidget(self.tabs)
        body.addWidget(left_card, 62)

        # Columna derecha: 4 tarjetas apiladas
        right_lay = QVBoxLayout()
        right_lay.setSpacing(10)

        # Tarjeta 1: Entrada de lluvia
        c_lluvia = QFrame()
        c_lluvia.setObjectName("card")
        cl_lay = QVBoxLayout(c_lluvia)
        cl_lay.setContentsMargins(14, 10, 14, 12)
        cl_lay.setSpacing(6)
        t1 = QLabel("ENTRADA DE LLUVIA POR QUEBRADA")
        t1.setObjectName("sectionTitle")
        cl_lay.addWidget(t1)

        self.sl_lluvia, self.lbl_lluvia = {}, {}
        for e in self.cuencas:
            r_lay = QHBoxLayout()
            lbl_n = QLabel(f"{e} · {NOMBRES[e]}")
            lbl_n.setFixedWidth(102)
            lbl_n.setStyleSheet(f"color: {Q_COL[e]}; font-weight: 700; font-size: 12px;")
            sl = QSlider(Qt.Orientation.Horizontal)
            sl.setRange(0, 15)  # pasos de 5 mm/h (0..75)
            sl.setValue(1)
            sl.setStyleSheet(slider_qss(Q_COL[e]))
            lbl_v = QLabel("5 mm/h")
            lbl_v.setFixedWidth(58)
            lbl_v.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
            lbl_v.setStyleSheet("font-family: Consolas; font-weight: 700; font-size: 12px;")
            sl.valueChanged.connect(lambda val, q=e: self._on_lluvia(q, val * 5))
            r_lay.addWidget(lbl_n)
            r_lay.addWidget(sl)
            r_lay.addWidget(lbl_v)
            cl_lay.addLayout(r_lay)
            self.sl_lluvia[e] = sl
            self.lbl_lluvia[e] = lbl_v
        right_lay.addWidget(c_lluvia)

        # Tarjeta 2: Estado de las estaciones (MEF)
        c_est = QFrame()
        c_est.setObjectName("card")
        ce_lay = QVBoxLayout(c_est)
        ce_lay.setContentsMargins(14, 10, 14, 12)
        ce_lay.setSpacing(6)
        t2 = QLabel("ESTADO DE LAS ESTACIONES (MEF)")
        t2.setObjectName("sectionTitle")
        ce_lay.addWidget(t2)

        self.est_widgets = {}
        for e in self.cuencas:
            row = QFrame()
            row.setObjectName("subrow")
            r_lay = QHBoxLayout(row)
            r_lay.setContentsMargins(10, 6, 10, 6)
            r_lay.setSpacing(8)
            lbl_q = QLabel(e)
            lbl_q.setFixedWidth(26)
            lbl_q.setStyleSheet(f"color: {Q_COL[e]}; font-weight: 800; font-size: 12px;")
            badge = QLabel("NORMAL")
            badge.setAlignment(Qt.AlignmentFlag.AlignCenter)
            badge.setFixedSize(96, 22)
            badge.setStyleSheet(self._badge_qss(NIV_COL[0]))
            det = QLabel("r = 0.00 | Real/Rec: -/-")
            det.setStyleSheet(f"color: {MUTED}; font-family: Consolas; font-size: 11px;")
            r_lay.addWidget(lbl_q)
            r_lay.addWidget(badge)
            r_lay.addWidget(det, 1)
            ce_lay.addWidget(row)
            self.est_widgets[e] = {"badge": badge, "det": det}
        right_lay.addWidget(c_est)

        # Tarjeta 3: Plan de evacuación
        c_plan = QFrame()
        c_plan.setObjectName("card")
        cp_lay = QVBoxLayout(c_plan)
        cp_lay.setContentsMargins(14, 10, 14, 12)
        cp_lay.setSpacing(6)
        t3 = QLabel("PLAN DE EVACUACIÓN (DIJKSTRA + POSET)")
        t3.setObjectName("sectionTitle")
        cp_lay.addWidget(t3)

        self.plan_container = QWidget()
        self.plan_lay = QVBoxLayout(self.plan_container)
        self.plan_lay.setContentsMargins(0, 0, 0, 0)
        self.plan_lay.setSpacing(5)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setFixedHeight(112)
        scroll.setWidget(self.plan_container)
        cp_lay.addWidget(scroll)

        self.lbl_aislados = QLabel("")
        self.lbl_aislados.setVisible(False)
        self.lbl_aislados.setStyleSheet(
            "background-color: #fef2f2; color: #b91c1c; border: 1px solid #fecaca; "
            "border-radius: 6px; padding: 5px 8px; font-size: 11px; font-weight: 700;"
        )
        cp_lay.addWidget(self.lbl_aislados)
        right_lay.addWidget(c_plan)

        # Tarjeta 4: Bitácora y auditoría causal
        c_log = QFrame()
        c_log.setObjectName("card")
        clog_lay = QVBoxLayout(c_log)
        clog_lay.setContentsMargins(14, 10, 14, 12)
        clog_lay.setSpacing(6)
        t4 = QLabel("BITÁCORA Y AUDITORÍA CAUSAL")
        t4.setObjectName("sectionTitle")
        clog_lay.addWidget(t4)

        self.txt_log = QPlainTextEdit()
        self.txt_log.setObjectName("logBox")
        self.txt_log.setReadOnly(True)
        clog_lay.addWidget(self.txt_log)
        right_lay.addWidget(c_log, 1)

        body.addLayout(right_lay, 38)
        main_lay.addLayout(body, 1)

        # 4. Barra de estado inferior
        sb = QStatusBar(self)
        self.setStatusBar(sb)
        self.lbl_status_left = QLabel("Listo. Ajusta la lluvia y presiona 'Avanzar +10 min'.")
        self.lbl_status_right = QLabel("Modelo didáctico con datos sintéticos")
        self.lbl_status_right.setStyleSheet(f"color: {MUTED};")
        sb.addWidget(self.lbl_status_left)
        sb.addPermanentWidget(self.lbl_status_right)

    @staticmethod
    def _badge_qss(color):
        return (
            f"background-color: {color}; color: #ffffff; border-radius: 11px; "
            "font-size: 10px; font-weight: 700; padding: 0 6px;"
        )

    # ------------------------------------------------------------ eventos
    def _on_lluvia(self, e, val):
        self.lbl_lluvia[e].setText(f"{int(val)} mm/h")

    def _on_p(self, val):
        self.lbl_p.setText(f"{val / 1000.0:.3f}")
        self._dibujar_hamming()

    def _avanzar(self):
        lluvia = {e: float(s.value() * 5) for e, s in self.sl_lluvia.items()}
        p = round(self.sl_p.value() / 1000.0, 3)
        self.sistema.usar_hamming = self.chk_hamming.isChecked()
        r = self.sistema.paso(self.t, lluvia, p)
        self.t += PASO_MIN
        self.hist["t"].append(r["t"])
        for e in self.cuencas:
            self.hist["lluvia"][e].append(lluvia[e])
            self.hist["niv"][e].append(r["niveles"][e])
            if f_riesgo_a_simbolo(r["riesgo_real"][e]) != r["simbolos"][e]:
                self.hist["corrupta"].append((r["t"], e, r["niveles"][e]))
        self.ultimo = r
        self._refrescar(r)

    def _reiniciar(self):
        self._detener()
        self._reiniciar_estado()
        for e, sl in self.sl_lluvia.items():
            sl.setValue(1)
            self.lbl_lluvia[e].setText("5 mm/h")
        self._refrescar(None)

    def _toggle_play(self, nombre):
        if self._playing:
            self._detener()
            return
        self._reiniciar()
        self._perfil, self._idx, self._playing = self.perfiles[nombre], 0, True
        (self.btn_base if nombre == "base" else self.btn_ext).setText("Pausar")
        self._tick()
        if self._playing:
            self._timer.start(INTERVALO_MS)

    def _tick(self):
        if not self._playing:
            return
        for e, v in self._perfil[self._idx].items():
            step = int(round(v / 5.0))
            self.sl_lluvia[e].setValue(step)
            self.lbl_lluvia[e].setText(f"{int(v)} mm/h")
        self._avanzar()
        self._idx += 1
        if self._idx >= len(self._perfil):
            self._detener()

    def _detener(self):
        self._playing = False
        self._timer.stop()
        self.btn_base.setText("Tormenta base")
        self.btn_ext.setText("Tormenta extrema")

    def closeEvent(self, event):
        self._detener()
        super().closeEvent(event)

    # ------------------------------------------------------------ refresco
    def _refrescar(self, r):
        self._actualizar_panel_derecho(r)
        self._dibujar_red(r)
        self._dibujar_tiempo()
        self._dibujar_hamming()
        self._dibujar_poset()

    def _limpiar_plan(self):
        while self.plan_lay.count():
            item = self.plan_lay.takeAt(0)
            w = item.widget()
            if w is not None:
                w.deleteLater()

    def _actualizar_panel_derecho(self, r):
        self._limpiar_plan()

        if r is None:
            self.lbl_tiempo.setText("t = 0 min")
            for e, w in self.est_widgets.items():
                w["badge"].setText("NORMAL")
                w["badge"].setStyleSheet(self._badge_qss(NIV_COL[0]))
                w["det"].setText("r = 0.00 | Real/Rec: -/-")
                w["det"].setStyleSheet(f"color: {MUTED}; font-family: Consolas; font-size: 11px;")
            lbl_vacio = QLabel("Sin sectores bajo alerta: no se ordena evacuación.")
            lbl_vacio.setStyleSheet(f"color: {MUTED}; font-size: 11px; padding: 6px;")
            self.plan_lay.addWidget(lbl_vacio)
            self.plan_lay.addStretch()
            self.lbl_aislados.setVisible(False)
            self.txt_log.setPlainText("Listo. Ajusta la lluvia o reproduce una tormenta.")
            self.lbl_status_left.setText("t = 0 min  |  Sin lecturas todavía")
            return

        self.lbl_tiempo.setText(f"t = {r['t']} min")
        for e, w in self.est_widgets.items():
            niv = r["niveles"][e]
            sim_real = f_riesgo_a_simbolo(r["riesgo_real"][e])
            sim_rec = r["simbolos"][e]
            corrupta = sim_real != sim_rec
            bajando = "_BAJANDO_" in r["estados"][e]
            w["badge"].setText(NIVELES[niv] + (" ↓" if bajando else ""))
            w["badge"].setStyleSheet(self._badge_qss(NIV_COL[niv]))
            w["det"].setText(
                f"r = {r['riesgo_real'][e]:.2f} | {sim_real}/{sim_rec}" + ("  (!) CORRUPTA" if corrupta else "")
            )
            w["det"].setStyleSheet(
                f"color: {DANGER if corrupta else FG}; font-family: Consolas; font-size: 11px; "
                f"font-weight: {'700' if corrupta else '400'};"
            )

        if r["plan"]:
            for p in r["plan"]:
                row = QFrame()
                row.setObjectName("subrow")
                rl = QHBoxLayout(row)
                rl.setContentsMargins(8, 4, 8, 4)
                rl.setSpacing(8)
                pill = QLabel(f"#{p['orden']}")
                pill.setAlignment(Qt.AlignmentFlag.AlignCenter)
                pill.setFixedSize(28, 20)
                pill.setStyleSheet(
                    f"background-color: {PRIMARY}; color: white; border-radius: 10px; "
                    "font-size: 10px; font-weight: 700;"
                )
                txt = QLabel(
                    f"<b>{p['sector']} → {p['refugio']}</b> &nbsp; "
                    f"<span style='color:{MUTED};'>({p['tiempo_min']:.1f} min)</span> &nbsp; "
                    f"<span style='font-family:Consolas; font-size:11px;'>{' > '.join(p['ruta'])}</span>"
                )
                rl.addWidget(pill)
                rl.addWidget(txt, 1)
                self.plan_lay.addWidget(row)
        else:
            lbl_vacio = QLabel("Sin sectores bajo alerta: no se ordena evacuación.")
            lbl_vacio.setStyleSheet(f"color: {MUTED}; font-size: 11px; padding: 6px;")
            self.plan_lay.addWidget(lbl_vacio)
        self.plan_lay.addStretch()

        if r["aislados"]:
            self.lbl_aislados.setText(f"SECTORES AISLADOS (sin ruta a refugio): {', '.join(r['aislados'])}")
            self.lbl_aislados.setVisible(True)
        else:
            self.lbl_aislados.setVisible(False)

        ev = sorted(self.sistema.eventos.items(), key=lambda kv: kv[1])
        viol = self.poset.validar_bitacora(self.sistema.eventos)
        log_lines = [
            f"[t = {r['t']} min] Eventos: "
            + (", ".join(f"{k}({v:.0f})" for k, v in ev) if ev else "ninguno")
        ]
        if not viol:
            log_lines.append("-> Auditoría poset: coherente (sin violaciones causales).")
        else:
            a, b, ta, tb = viol[0]
            log_lines.append(f"-> VIOLACIÓN CAUSAL: '{a}' (t={ta:.0f}) ocurrió después de '{b}' (t={tb:.0f}).")
        self.txt_log.setPlainText("\n".join(log_lines))

        s = self.sistema
        tot = max(s.lecturas_totales, 1)
        h_txt = "ON" if self.chk_hamming.isChecked() else "OFF"
        v_txt = "OK" if not viol else f"{len(viol)} violación(es)"
        self.lbl_status_left.setText(
            f"Lecturas: {s.lecturas_totales}  |  Correcciones Hamming: {s.correcciones}  |  "
            f"Erradas: {s.lecturas_erradas} ({s.lecturas_erradas / tot:.0%})  |  "
            f"Hamming: {h_txt}  |  Poset: {v_txt}"
        )

    # ------------------------------------------------------------ gráficos
    def _dibujar_red(self, r):
        fig = self.fig["Red vial y rutas"]
        fig.clear()
        ax = fig.add_subplot(111)
        ax.set_facecolor(BG)
        ax.set_axis_off()
        niveles = r["niveles"] if r else {e: 0 for e in self.cuencas}
        for u, v, est in self.tramos:
            niv = niveles[est] if est else 0
            (x1, y1), (x2, y2) = XY[u], XY[v]
            col = "#94a3b8" if (est is None or niv == 0) else NIV_COL[niv]
            ax.plot([x1, x2], [y1, y2], color=col, lw=2.6 if niv < 3 else 3.0,
                    ls="--" if niv == 3 else "-", zorder=1, solid_capstyle="round")
            if est:
                vertical = abs(x2 - x1) < 1
                ax.text(
                    (x1 + x2) / 2 + (-0.35 if vertical else 0),
                    (y1 + y2) / 2 + (0 if vertical else 0.2),
                    est, color=Q_COL[est], fontsize=8.5, fontweight="bold", ha="center", va="center", zorder=5
                )
        if r:
            for p in r["plan"]:
                xs, ys = zip(*[XY[n] for n in p["ruta"]])
                ax.plot(xs, ys, color=RUTA_COL, lw=9, alpha=0.22, zorder=2, solid_capstyle="round")
                for a, b in zip(p["ruta"], p["ruta"][1:]):
                    ax.annotate(
                        "", xy=XY[b], xytext=XY[a], zorder=3,
                        arrowprops=dict(arrowstyle="-|>", color=RUTA_COL, lw=2.2, shrinkA=11, shrinkB=11)
                    )
        orden = {p["sector"]: p["orden"] for p in r["plan"]} if r else {}
        for n, (x, y) in XY.items():
            if n[0] == "S":
                niv = niveles[self.sectores[n]["estacion"]]
                ax.scatter([x], [y], s=640, color=NIV_COL[niv], ec=FG, lw=1.4, zorder=4)
                ax.text(x, y, n, ha="center", va="center", fontsize=9, fontweight="bold", color="white", zorder=6)
                if n in orden:
                    ax.text(
                        x + 0.38, y + 0.42, f"#{orden[n]}", fontsize=9, fontweight="bold", color="white", zorder=7,
                        bbox=dict(boxstyle="round,pad=0.25", fc=RUTA_COL, ec="none")
                    )
            elif n[0] == "R":
                ax.scatter([x], [y], s=560, marker="s", color="#059669", ec=FG, lw=1.4, zorder=4)
                ax.text(x, y, n, ha="center", va="center", fontsize=9, fontweight="bold", color="white", zorder=6)
            else:
                ax.scatter([x], [y], s=110, color="#e2e8f0", ec="#475569", zorder=4)
                ax.text(x, y + 0.36, n, ha="center", fontsize=8, color=MUTED, zorder=6)

        leg = [Patch(color=NIV_COL[i], label=NIVELES[i]) for i in range(4)] + [
            Line2D([0], [0], color=RUTA_COL, lw=4, alpha=0.75, label="ruta óptima")
        ]
        ax.legend(handles=leg, loc="lower left", ncol=5, fontsize=8, frameon=False, labelcolor=FG, bbox_to_anchor=(0.0, -0.04))
        titulo = f"Red vial - t = {r['t']} min" if r else "Red vial - estado inicial"
        if r and r["aislados"]:
            titulo += f" | AISLADOS: {', '.join(r['aislados'])}"
        ax.set_title(titulo, color=DANGER if (r and r["aislados"]) else FG, fontsize=11, fontweight="bold")
        ax.set_xlim(-0.9, 9.9)
        ax.set_ylim(-2.1, 4.4)
        fig.subplots_adjust(left=0.01, right=0.99, top=0.92, bottom=0.08)
        self.cv["Red vial y rutas"].draw_idle()

    def _dibujar_tiempo(self):
        fig = self.fig["Evolución de alerta"]
        fig.clear()
        a1, a2 = fig.subplots(2, 1, sharex=True, gridspec_kw={"height_ratios": [1, 1.1]})
        for ax in (a1, a2):
            estilo_ejes(ax)
        h = self.hist
        for e in self.cuencas:
            if h["t"]:
                a1.plot(h["t"], h["lluvia"][e], marker="o", ms=4, lw=2, color=Q_COL[e], label=f"{e} ({NOMBRES[e]})")
        a1.set_ylabel("Lluvia (mm/h)")
        a1.set_ylim(-2, 80)
        if h["t"]:
            a1.legend(fontsize=8, frameon=False, labelcolor=FG, loc="upper left")
        off = {"Q1": 0.07, "Q2": 0.0, "Q3": -0.07}
        for e in self.cuencas:
            if h["t"]:
                a2.step(h["t"], [n + off[e] for n in h["niv"][e]], where="post", lw=2.2, color=Q_COL[e])
        for (t, e, niv) in h["corrupta"]:
            a2.scatter([t], [niv + off[e]], marker="X", s=90, color="#fee2e2", ec=DANGER, lw=1.2, zorder=5)
        if h["corrupta"]:
            a2.scatter([], [], marker="X", color="#fee2e2", ec=DANGER, label="lectura corrupta")
            a2.legend(fontsize=8, frameon=False, labelcolor=FG, loc="upper left")
        a2.set_yticks([0, 1, 2, 3])
        a2.set_yticklabels(NIVELES)
        a2.set_ylim(-0.3, 3.5)
        a2.set_xlabel("Tiempo (min)")
        a2.set_ylabel("Nivel MEF")
        if not h["t"]:
            a1.text(0.5, 0.5, "Presiona 'Avanzar +10 min' para iniciar la simulación", transform=a1.transAxes, ha="center", color=MUTED)
        a1.set_title("Lluvia real y nivel de alerta por estación", fontsize=10.5, fontweight="bold")
        fig.subplots_adjust(left=0.13, right=0.97, top=0.92, bottom=0.12, hspace=0.12)
        self.cv["Evolución de alerta"].draw_idle()

    def _dibujar_hamming(self):
        fig = self.fig["Curva Hamming(7,4)"]
        fig.clear()
        ax = fig.add_subplot(111)
        estilo_ejes(ax)
        ps = np.linspace(0, 0.6, 300)
        ax.plot(ps, [prob_error_palabra_sin_codigo(p) for p in ps], color=DANGER, lw=2.4, label="Sin código (4 bits)")
        ax.plot(ps, [prob_error_palabra_hamming(p) for p in ps], color=PRIMARY, lw=2.4, label="Hamming(7,4)")
        p = self.sl_p.value() / 1000.0
        ax.axvline(p, color=FG, ls="--", lw=1.2)
        ax.scatter([p, p], [prob_error_palabra_sin_codigo(p), prob_error_palabra_hamming(p)], color=[DANGER, PRIMARY], zorder=5, s=46)
        ax.text(
            p + 0.008, 0.06,
            f"p = {p:.3f}\nSin código: {prob_error_palabra_sin_codigo(p):.1%}\nHamming: {prob_error_palabra_hamming(p):.1%}",
            color=FG, fontsize=9, va="bottom"
        )
        ax.axvline(0.5, color=MUTED, ls=":", lw=1)
        ax.text(0.505, 0.5, "p = 0.5\n(cruce)", color=MUTED, fontsize=8)
        ax.set_xlim(0, 0.6)
        ax.set_ylim(0, 1.02)
        ax.set_xlabel("Probabilidad de inversión de bit (p)")
        ax.set_ylabel("Probabilidad de palabra errada")
        ax.legend(fontsize=9, frameon=False, labelcolor=FG, loc="upper left")
        s = self.sistema
        tot = max(s.lecturas_totales, 1)
        ax.set_title(
            f"Telemetría: {s.lecturas_totales} lecturas | {s.correcciones} correcciones | "
            f"{s.lecturas_erradas} erradas ({s.lecturas_erradas / tot:.0%})",
            fontsize=10.5, fontweight="bold"
        )
        fig.subplots_adjust(left=0.1, right=0.97, top=0.92, bottom=0.13)
        self.cv["Curva Hamming(7,4)"].draw_idle()

    def _dibujar_poset(self):
        fig = self.fig["Poset causal"]
        fig.clear()
        ax = fig.add_subplot(111)
        ax.set_facecolor(BG)
        ax.set_axis_off()
        ev = self.sistema.eventos
        for a, b in self.poset.relacion_cobertura():
            (x1, y1), (x2, y2) = HASSE_POS[a], HASSE_POS[b]
            vivo = a in ev and b in ev
            ax.plot([x1, x2], [y1, y2], color=PRIMARY if vivo else "#cbd5e1", lw=2.2 if vivo else 1.3, zorder=1)
        for e, (x, y) in HASSE_POS.items():
            if e in ev:
                ax.text(
                    x, y, f"{HASSE_ETQ[e]}\nt = {ev[e]:.0f}", ha="center", va="center", fontsize=8,
                    color="white", fontweight="bold", zorder=3,
                    bbox=dict(boxstyle="round,pad=0.35", fc="#15803d", ec="#14532d", lw=1)
                )
            else:
                ax.text(
                    x, y, HASSE_ETQ[e], ha="center", va="center", fontsize=8, color="#475569", zorder=3,
                    bbox=dict(boxstyle="round,pad=0.35", fc="#f1f5f9", ec="#94a3b8", lw=1)
                )
        viol = self.poset.validar_bitacora(ev)
        ax.set_title(
            "Diagrama de Hasse del poset causal (en verde: eventos ocurridos)\n"
            + ("Bitácora coherente" if not viol else f"{len(viol)} violación(es) causal(es) detectada(s)"),
            fontsize=9.5, fontweight="bold", color=FG if not viol else DANGER
        )
        ax.set_xlim(-3.7, 4.6)
        ax.set_ylim(-0.7, 4.6)
        fig.subplots_adjust(left=0.01, right=0.99, top=0.9, bottom=0.02)
        self.cv["Poset causal"].draw_idle()


def main():
    app = QApplication(sys.argv)
    app.setFont(QFont("Segoe UI", 10))
    app.setStyleSheet(QSS)
    win = EvaQWindow()
    win.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()