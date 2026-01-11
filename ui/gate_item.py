from PyQt6.QtCore import pyqtSignal, Qt, QPoint
from PyQt6.QtWidgets import QLabel

from ui.port_widget import PortWidget


def _gate_color(gate_type: str) -> str:
    # яркие “акцентные” цвета
    return {
        "AND":  "#2563eb",  # blue
        "OR":   "#f59e0b",  # amber
        "NOT":  "#8b5cf6",  # violet
        "XOR":  "#10b981",  # emerald
        "NAND": "#ef4444",  # red
        "NOR":  "#06b6d4",  # cyan
        "XNOR": "#f97316",  # orange
    }.get(gate_type, "#3b82f6")


class GateItem(QLabel):
    selected_as_output = pyqtSignal(str)

    def __init__(self, gate_type: str, node_id: str, parent=None):
        super().__init__(parent)
        self.gate_type = gate_type
        self.node_id = node_id

        self.setText(gate_type)
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.setFixedSize(110, 70)

        self.inputs_count = 1 if gate_type == "NOT" else 2

        self.input_ports: list[PortWidget] = []
        for i in range(self.inputs_count):
            p = PortWidget(kind="in", index=i, parent=self)
            self.input_ports.append(p)

        self.output_port = PortWidget(kind="out", index=0, parent=self)

        self._dragging = False
        self._drag_offset = QPoint(0, 0)

        self._is_output = False
        self._apply_style()
        self._layout_ports()

    def set_as_output(self, is_out: bool):
        self._is_output = bool(is_out)
        self._apply_style()

    def _apply_style(self):
        base = _gate_color(self.gate_type)
        glow = "0 0 0 3px #22c55e" if self._is_output else "none"

        self.setStyleSheet(f"""
            QLabel {{
                background: {base};
                color: white;
                border: 2px solid rgba(255,255,255,0.25);
                border-radius: 12px;
                font-weight: 900;
                letter-spacing: 0.5px;
            }}
        """)
        # “подсветку” имитируем зелёной рамкой через setGraphicsEffect не трогаем,
        # проще — поменяем border у портов/рамку через родителя при необходимости.

    def _layout_ports(self):
        if self.inputs_count == 1:
            self.input_ports[0].move(6, self.height() // 2 - 7)
        else:
            self.input_ports[0].move(6, self.height() // 3 - 7)
            self.input_ports[1].move(6, 2 * self.height() // 3 - 7)

        self.output_port.move(self.width() - 20, self.height() // 2 - 7)
        for p in self.input_ports:
            p.show()
        self.output_port.show()

    def set_ports_callback(self, callback):
        for p in self.input_ports:
            p.clicked.connect(lambda port, g=self: callback(port, g))
        self.output_port.clicked.connect(lambda port, g=self: callback(port, g))

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.RightButton:
            self.deleteLater()
            event.accept()
            return

        if event.button() == Qt.MouseButton.LeftButton:
            self._dragging = True
            self._drag_offset = event.position().toPoint()
            self.raise_()
            event.accept()
            return

        super().mousePressEvent(event)

    def mouseMoveEvent(self, event):
        if self._dragging:
            parent = self.parentWidget()
            if parent is None:
                return

            mouse_pos = self.mapToParent(event.position().toPoint())
            new_x = mouse_pos.x() - self._drag_offset.x()
            new_y = mouse_pos.y() - self._drag_offset.y()

            max_x = parent.width() - self.width()
            max_y = parent.height() - self.height()

            new_x = max(0, min(new_x, max_x))
            new_y = max(0, min(new_y, max_y))

            self.move(new_x, new_y)
            parent.update()
            event.accept()
            return

        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self._dragging = False
            event.accept()
            return
        super().mouseReleaseEvent(event)

    def mouseDoubleClickEvent(self, event):
        self.selected_as_output.emit(self.node_id)
        event.accept()
