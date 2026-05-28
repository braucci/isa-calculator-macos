#!/usr/bin/env python3
"""
main.py - ISA Calculator, applicazione PySide6 (Qt 6).

Interfaccia grafica per il calcolo delle grandezze termofluidodinamiche
dell'atmosfera standard internazionale (ISO 2533).

Il motore fisico e' in atmosphere.py; questo file contiene solo la UI
e il binding fra il modello e i widget Qt. La separazione e' netta:
nessuna formula fisica qui, nessuna chiamata Qt in atmosphere.py.

Toolkit: PySide6 (binding Qt ufficiale, licenza LGPL).
Grafici:  Matplotlib con backend QtAgg.
"""
from __future__ import annotations

import sys
from pathlib import Path

# Permette l'esecuzione "in-place" da src/ senza installazione
sys.path.insert(0, str(Path(__file__).resolve().parent))

from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QLabel, QSlider, QDoubleSpinBox,
    QVBoxLayout, QHBoxLayout, QGridLayout, QGroupBox, QFrame, QSizePolicy,
)
from PySide6.QtCore import Qt
from PySide6.QtGui import QFont

# Backend Matplotlib per Qt - va impostato prima di importare pyplot/figure
import matplotlib
matplotlib.use("QtAgg")
from matplotlib.figure import Figure
from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg as FigureCanvas

from atmosphere import compute, profile, AtmosphericState, H_MAX, H_TP

APP_NAME = "ISA Calculator"
VERSION = "1.0.0"

# Lo slider Qt lavora con interi: usiamo un fattore di scala per avere
# una risoluzione di 0.1 m sulla quota (0..200000 step interi = 0..20000 m).
SLIDER_SCALE = 10  # 1 step slider = 0.1 m


# ===========================================================================
# WIDGET DEL GRAFICO (Matplotlib embedded)
# ===========================================================================
class PlotPanel(FigureCanvas):
    """Pannello con i tre profili T(h), p(h), rho(h) e marker mobili."""

    def __init__(self):
        self.fig = Figure(figsize=(11.0, 4.8), layout="constrained", dpi=100)
        super().__init__(self.fig)
        self.setSizePolicy(QSizePolicy.Policy.Expanding,
                           QSizePolicy.Policy.Expanding)
        self._build()

    def _build(self):
        states = profile(0.0, H_MAX, n=401)
        h_km = [s.altitude / 1000.0 for s in states]
        T    = [s.temperature        for s in states]
        p_k  = [s.pressure / 1000.0  for s in states]   # kPa
        rho  = [s.density            for s in states]

        self.ax_T   = self.fig.add_subplot(1, 3, 1)
        self.ax_p   = self.fig.add_subplot(1, 3, 2)
        self.ax_rho = self.fig.add_subplot(1, 3, 3)

        self.ax_T.plot(T,    h_km, color="#c0392b", linewidth=1.7)
        self.ax_p.plot(p_k,  h_km, color="#27632a", linewidth=1.7)
        self.ax_rho.plot(rho, h_km, color="#b8860b", linewidth=1.7)

        for ax, title, xlabel in [
            (self.ax_T,   "Temperatura T(h)",    "T  [K]"),
            (self.ax_p,   "Pressione p(h)",      "p  [kPa]"),
            (self.ax_rho, "Densita' \u03c1(h)", "\u03c1  [kg/m\u00b3]"),
        ]:
            ax.set_title(title, fontsize=10, pad=6)
            ax.set_xlabel(xlabel, fontsize=9)
            ax.set_ylabel("Quota  h  [km]", fontsize=9)
            ax.grid(True, which="both", alpha=0.35, linewidth=0.5)
            ax.tick_params(labelsize=8)
            ax.axhline(H_TP / 1000.0, color="#888", linestyle="--",
                       linewidth=0.7, zorder=1)

        self.ax_T.text(0.97, H_TP / 1000.0 + 0.5, "Tropopausa",
                       transform=self.ax_T.get_yaxis_transform(),
                       fontsize=7, color="#555", ha="right", va="bottom")

        (self.m_T,)   = self.ax_T.plot([T[0]],   [h_km[0]], "o",
                                       markersize=9, markerfacecolor="#e74c3c",
                                       markeredgecolor="black",
                                       markeredgewidth=1.2, zorder=5)
        (self.m_p,)   = self.ax_p.plot([p_k[0]], [h_km[0]], "o",
                                       markersize=9, markerfacecolor="#2ecc71",
                                       markeredgecolor="black",
                                       markeredgewidth=1.2, zorder=5)
        (self.m_rho,) = self.ax_rho.plot([rho[0]], [h_km[0]], "o",
                                         markersize=9, markerfacecolor="#f1c40f",
                                         markeredgecolor="black",
                                         markeredgewidth=1.2, zorder=5)

    def update_markers(self, state: AtmosphericState):
        h_km = state.altitude / 1000.0
        self.m_T.set_data([state.temperature],       [h_km])
        self.m_p.set_data([state.pressure / 1000.0], [h_km])
        self.m_rho.set_data([state.density],         [h_km])
        self.draw_idle()


# ===========================================================================
# FINESTRA PRINCIPALE
# ===========================================================================
class IsaWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle(f"{APP_NAME} \u2014 Atmosfera Standard")
        self.resize(1000, 1000)
        self.setMinimumSize(760, 720)

        central = QWidget()
        self.setCentralWidget(central)
        root = QVBoxLayout(central)
        root.setContentsMargins(16, 16, 16, 16)
        root.setSpacing(12)

        # ---------------- PANNELLO SUPERIORE: input + output ----------------
        top = QHBoxLayout()
        top.setSpacing(18)
        root.addLayout(top)

        # --- Colonna sinistra: INPUT ---
        in_group = QGroupBox("Quota di volo")
        in_layout = QVBoxLayout(in_group)
        top.addWidget(in_group, stretch=1)

        # Riga spin button
        spin_row = QHBoxLayout()
        spin_label = QLabel("Quota geopotenziale h:")
        self.spin = QDoubleSpinBox()
        self.spin.setRange(0.0, H_MAX)
        self.spin.setDecimals(1)
        self.spin.setSingleStep(50.0)
        self.spin.setSuffix(" m")
        self.spin.setValue(0.0)
        spin_row.addWidget(spin_label)
        spin_row.addWidget(self.spin)
        spin_row.addStretch()
        in_layout.addLayout(spin_row)

        # Slider
        self.slider = QSlider(Qt.Orientation.Horizontal)
        self.slider.setRange(0, int(H_MAX * SLIDER_SCALE))
        self.slider.setValue(0)
        self.slider.setTickInterval(int(5000 * SLIDER_SCALE))
        self.slider.setTickPosition(QSlider.TickPosition.TicksBelow)
        in_layout.addWidget(self.slider)

        # Etichette tacche
        ticks_row = QHBoxLayout()
        for txt in ["0", "5", "11 (TP)", "15", "20"]:
            lab = QLabel(txt)
            lab.setStyleSheet("color: gray; font-size: 10px;")
            ticks_row.addWidget(lab)
            ticks_row.addStretch()
        in_layout.addLayout(ticks_row)

        # Nota didattica
        note = QLabel(
            "Modello valido per 0 \u2264 h \u2264 20 km.\n"
            "Troposfera: lapse rate a = \u22120.0065 K/m.\n"
            "Stratosfera bassa: regione isoterma (T = 216.65 K)."
        )
        note.setStyleSheet("color: gray; font-style: italic; font-size: 11px;")
        note.setWordWrap(True)
        in_layout.addWidget(note)
        in_layout.addStretch()

        # --- Colonna destra: OUTPUT ---
        out_group = QGroupBox("Grandezze calcolate")
        out_layout = QGridLayout(out_group)
        out_layout.setVerticalSpacing(8)
        out_layout.setHorizontalSpacing(12)
        top.addWidget(out_group, stretch=1)

        self.rows_def = [
            ("Temperatura  T",                "K"),
            ("Temperatura  T",                "\u00b0C"),
            ("Pressione  p",                  "Pa"),
            ("Pressione  p",                  "kPa"),
            ("Rapporto  \u03b4 = p/p\u2080",  ""),
            ("Densita'  \u03c1",              "kg/m\u00b3"),
            ("Densita' relativa  \u03c3",     ""),
            ("Velocita' del suono  a",        "m/s"),
            ("Viscosita' dinamica  \u03bc",   "Pa\u00b7s"),
        ]
        mono = QFont("Menlo")
        mono.setStyleHint(QFont.StyleHint.Monospace)

        self.value_labels: list[QLabel] = []
        for i, (label, unit) in enumerate(self.rows_def):
            name = QLabel(label)
            value = QLabel("\u2014")
            value.setFont(mono)
            value.setAlignment(Qt.AlignmentFlag.AlignRight
                               | Qt.AlignmentFlag.AlignVCenter)
            unit_l = QLabel(unit)
            unit_l.setStyleSheet("color: gray;")
            out_layout.addWidget(name,   i, 0)
            out_layout.addWidget(value,  i, 1)
            out_layout.addWidget(unit_l, i, 2)
            self.value_labels.append(value)
        out_layout.setColumnStretch(0, 1)

        # Separatore
        line = QFrame()
        line.setFrameShape(QFrame.Shape.HLine)
        line.setFrameShadow(QFrame.Shadow.Sunken)
        root.addWidget(line)

        # ---------------- PANNELLO INFERIORE: grafici ----------------
        self.plot = PlotPanel()
        root.addWidget(self.plot, stretch=1)

        # ---------------- SEGNALI ----------------
        # Slider <-> SpinButton sincronizzati, entrambi ricalcolano
        self.slider.valueChanged.connect(self._on_slider)
        self.spin.valueChanged.connect(self._on_spin)

        self._refresh(0.0)

    # -------------------------------------------------------------------
    def _on_slider(self, value_int: int):
        h = value_int / SLIDER_SCALE
        # Aggiorna lo spin senza ritrigger ricorsivo
        self.spin.blockSignals(True)
        self.spin.setValue(h)
        self.spin.blockSignals(False)
        self._refresh(h)

    def _on_spin(self, h: float):
        self.slider.blockSignals(True)
        self.slider.setValue(int(round(h * SLIDER_SCALE)))
        self.slider.blockSignals(False)
        self._refresh(h)

    def _refresh(self, h: float):
        try:
            state = compute(h)
        except ValueError:
            return
        self._update_outputs(state)
        self.plot.update_markers(state)

    def _update_outputs(self, s: AtmosphericState):
        vals = [
            f"{s.temperature:.3f}",
            f"{s.temperature_celsius:.3f}",
            f"{s.pressure:.4e}",
            f"{s.pressure_kpa:.4f}",
            f"{s.pressure_ratio:.4f}",
            f"{s.density:.4e}",
            f"{s.density_ratio:.4f}",
            f"{s.sound_speed:.3f}",
            f"{s.dyn_viscosity:.4e}",
        ]
        for lbl, v in zip(self.value_labels, vals):
            lbl.setText(v)


def main() -> int:
    app = QApplication(sys.argv)
    app.setApplicationName(APP_NAME)
    app.setApplicationDisplayName(APP_NAME)
    win = IsaWindow()
    win.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
