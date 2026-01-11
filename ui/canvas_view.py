from dataclasses import dataclass
from typing import Optional

from PyQt6.QtWidgets import QWidget, QVBoxLayout, QLabel, QFrame
from PyQt6.QtCore import Qt, pyqtSignal, QPoint
from PyQt6.QtGui import QPainter, QPen, QColor

from ui.port_widget import PortWidget


@dataclass
class Wire:
    from_gate: object
    from_port: PortWidget
    to_gate: object
    to_port: PortWidget
    value: Optional[int] = None


class CanvasFrame(QFrame):
    clicked = pyqtSignal(int, int)  # клик по пустому месту (x, y)

    def __init__(self):
        super().__init__()
        self.wires: list[Wire] = []

        # внешний вид полотна
        self.setStyleSheet("""
            QFrame {
                background: #0b1220;
                border: 1px solid #1f2a37;
                border-radius: 14px;
            }
        """)

    def mousePressEvent(self, event):
        # ПКМ по проводу — удалить провод
        if event.button() == Qt.MouseButton.RightButton:
            pos = event.position().toPoint()
            idx = self._find_wire_near_point(pos, tolerance=7)
            if idx is not None:
                self.wires.pop(idx)
                self.update()
                event.accept()
                return

        # ЛКМ по фону — для добавления
        if event.button() == Qt.MouseButton.LeftButton:
            pos = event.position()
            self.clicked.emit(int(pos.x()), int(pos.y()))

        super().mousePressEvent(event)

    def paintEvent(self, event):
        super().paintEvent(event)

        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        # 1) Рисуем сетку
        self._draw_grid(painter)

        # 2) Рисуем провода
        for w in list(self.wires):
            if not self._wire_is_alive(w):
                continue

            if w.value is None:
                pen = QPen(QColor("#475569"), 2)   # серо-синий
            elif w.value == 0:
                pen = QPen(QColor("#64748b"), 3)   # серый
            else:
                pen = QPen(QColor("#22c55e"), 3)   # зеленый

            pen.setCapStyle(Qt.PenCapStyle.RoundCap)
            painter.setPen(pen)

            p1 = self._port_center_in_canvas(w.from_port)
            p2 = self._port_center_in_canvas(w.to_port)
            painter.drawLine(p1, p2)

    def _draw_grid(self, painter: QPainter):
        # легкая сетка, как в примерах
        step = 25
        rect = self.rect()

        minor = QPen(QColor("#0f1a2c"), 1)
        major = QPen(QColor("#12213a"), 1)

        # вертикали
        for x in range(0, rect.width() + 1, step):
            painter.setPen(major if x % (step * 4) == 0 else minor)
            painter.drawLine(x, 0, x, rect.height())

        # горизонтали
        for y in range(0, rect.height() + 1, step):
            painter.setPen(major if y % (step * 4) == 0 else minor)
            painter.drawLine(0, y, rect.width(), y)

    def _wire_is_alive(self, w: Wire) -> bool:
        if w.from_port is None or w.to_port is None:
            return False
        if w.from_port.parent() is None or w.to_port.parent() is None:
            return False
        return True

    def _port_center_in_canvas(self, port: PortWidget) -> QPoint:
        center_local = QPoint(port.width() // 2, port.height() // 2)
        return port.mapTo(self, center_local)

    def _find_wire_near_point(self, p: QPoint, tolerance: int = 6):
        best_idx = None
        best_dist = 10**9

        for i, w in enumerate(self.wires):
            if not self._wire_is_alive(w):
                continue

            a = self._port_center_in_canvas(w.from_port)
            b = self._port_center_in_canvas(w.to_port)
            dist = self._distance_point_to_segment(p, a, b)
            if dist <= tolerance and dist < best_dist:
                best_dist = dist
                best_idx = i

        return best_idx

    @staticmethod
    def _distance_point_to_segment(p: QPoint, a: QPoint, b: QPoint) -> float:
        px, py = p.x(), p.y()
        ax, ay = a.x(), a.y()
        bx, by = b.x(), b.y()

        abx = bx - ax
        aby = by - ay
        apx = px - ax
        apy = py - ay

        ab_len2 = abx * abx + aby * aby
        if ab_len2 == 0:
            dx = px - ax
            dy = py - ay
            return (dx * dx + dy * dy) ** 0.5

        t = (apx * abx + apy * aby) / ab_len2
        if t < 0:
            cx, cy = ax, ay
        elif t > 1:
            cx, cy = bx, by
        else:
            cx = ax + t * abx
            cy = ay + t * aby

        dx = px - cx
        dy = py - cy
        return (dx * dx + dy * dy) ** 0.5


class CanvasView(QWidget):
    def __init__(self):
        super().__init__()

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(8)

        title = QLabel("Схема")
        title.setStyleSheet("color: white; font-weight: 800; font-size: 14px;")
        layout.addWidget(title)

        self.canvas = CanvasFrame()
        self.canvas.setFrameShape(QFrame.Shape.StyledPanel)
        self.canvas.setMinimumSize(680, 560)
        layout.addWidget(self.canvas, 1)

        self._port_from: PortWidget | None = None

    def on_canvas_clicked(self, callback):
        self.canvas.clicked.connect(callback)

    def connect_gate_ports(self, gate):
        gate.set_ports_callback(self.on_port_clicked)

    def on_port_clicked(self, port: PortWidget, gate):
        if port.kind == "out":
            if self._port_from is not None:
                self._port_from.set_selected(False)

            self._port_from = port
            self._port_from.set_selected(True)
            return

        if port.kind == "in":
            if self._port_from is None:
                return

            from_gate = self._port_from.parent()
            to_gate = gate

            # запрет "сам на себя"
            if from_gate is to_gate:
                self._port_from.set_selected(False)
                self._port_from = None
                return

            # запрет: вход занят
            if self._input_already_connected(to_gate, port):
                self._port_from.set_selected(False)
                self._port_from = None
                return

            wire = Wire(
                from_gate=from_gate,
                from_port=self._port_from,
                to_gate=to_gate,
                to_port=port,
                value=None
            )
            self.canvas.wires.append(wire)

            self._port_from.set_selected(False)
            self._port_from = None
            self.canvas.update()

    def _input_already_connected(self, gate, input_port: PortWidget) -> bool:
        for w in self.canvas.wires:
            if w.to_port == input_port:
                return True
        return False
