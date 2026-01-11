from PyQt6.QtWidgets import QWidget, QVBoxLayout, QLabel, QPushButton, QGridLayout, QFrame
from PyQt6.QtCore import Qt, pyqtSignal


class PalettePanel(QWidget):
    gate_selected = pyqtSignal(str)

    def __init__(self):
        super().__init__()

        self._selected_gate = "AND"
        self._buttons = {}

        root = QVBoxLayout(self)
        root.setContentsMargins(12, 12, 12, 12)
        root.setSpacing(12)

        title = QLabel("Панель элементов")
        title.setStyleSheet("color: white; font-weight: 900; font-size: 14px;")
        root.addWidget(title)

        # --- card: INPUT/OUTPUT ---
        io_card = QFrame()
        io_card.setObjectName("card")
        io_layout = QVBoxLayout(io_card)
        io_layout.setContentsMargins(12, 12, 12, 12)
        io_layout.setSpacing(10)

        io_lbl = QLabel("Ввод / Вывод")
        io_lbl.setStyleSheet("color: #e5e7eb; font-weight: 800;")
        io_layout.addWidget(io_lbl)

        io_grid = QGridLayout()
        io_grid.setHorizontalSpacing(10)
        io_grid.setVerticalSpacing(10)
        io_layout.addLayout(io_grid)

        btn_in = self._make_btn("INPUT")
        btn_out = self._make_btn("OUTPUT", accent="#f59e0b")

        io_grid.addWidget(btn_in, 0, 0)
        io_grid.addWidget(btn_out, 0, 1)

        root.addWidget(io_card)

        # --- card: Gates ---
        gate_card = QFrame()
        gate_card.setObjectName("card")
        g_layout = QVBoxLayout(gate_card)
        g_layout.setContentsMargins(12, 12, 12, 12)
        g_layout.setSpacing(10)

        g_lbl = QLabel("Вентили")
        g_lbl.setStyleSheet("color: #e5e7eb; font-weight: 800;")
        g_layout.addWidget(g_lbl)

        grid = QGridLayout()
        grid.setHorizontalSpacing(10)
        grid.setVerticalSpacing(10)
        g_layout.addLayout(grid)

        gates = ["AND", "OR", "NOT", "XOR", "NAND", "NOR", "XNOR"]
        for i, g in enumerate(gates):
            b = self._make_btn(g)
            r = i // 2
            c = i % 2
            grid.addWidget(b, r, c)

        root.addWidget(gate_card)
        root.addStretch(1)

        # default selection
        self._buttons["AND"].setChecked(True)

        self.setStyleSheet("""
            QWidget { background: transparent; }
            #card {
                background: rgba(255,255,255,0.03);
                border: 1px solid rgba(255,255,255,0.06);
                border-radius: 14px;
            }
        """)

    def _make_btn(self, text: str, accent: str = "#3b82f6") -> QPushButton:
        btn = QPushButton(text)
        btn.setCheckable(True)
        btn.setCursor(Qt.CursorShape.PointingHandCursor)
        btn.clicked.connect(lambda checked, name=text: self._select_gate(name))

        btn.setStyleSheet(f"""
            QPushButton {{
                background: rgba(255,255,255,0.06);
                color: white;
                border: 1px solid rgba(255,255,255,0.10);
                border-radius: 12px;
                padding: 10px 12px;
                font-weight: 800;
            }}
            QPushButton:hover {{
                border: 1px solid rgba(255,255,255,0.18);
            }}
            QPushButton:checked {{
                background: {accent};
                border: 1px solid {accent};
            }}
        """)
        self._buttons[text] = btn
        return btn

    def _select_gate(self, name: str):
        self._selected_gate = name
        for g, b in self._buttons.items():
            b.setChecked(g == name)
        self.gate_selected.emit(name)

    def get_selected_gate(self) -> str:
        return self._selected_gate
