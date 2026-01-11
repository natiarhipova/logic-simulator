from PyQt6.QtCore import Qt, QPoint, pyqtSignal
from PyQt6.QtWidgets import QLabel

from ui.port_widget import PortWidget


class IOItem(QLabel):
    """INPUT/OUTPUT блок: рисуется как виджет, имеет порты и перетаскивается."""
    def __init__(self, kind: str, name: str, parent=None):
        super().__init__(parent)
        self.kind = kind  # "IN" или "OUT"
        self.name = name  # "A", "B", "C" или "OUT1"

        self.node_id = f"{kind}:{name}"

        self.setText(name if kind == "IN" else "OUTPUT")
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.setFixedSize(110, 60)

        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)

        # порты
        if self.kind == "IN":
            self.input_ports = []
            self.output_port = PortWidget(kind="out", index=0, parent=self)
        else:
            self.input_ports = [PortWidget(kind="in", index=0, parent=self)]
            self.output_port = None

        self._layout_ports()

        # drag
        self._dragging = False
        self._drag_offset = QPoint(0, 0)

        self._apply_style()

    def _apply_style(self):
        # красивый стиль (под тёмный UI)
        if self.kind == "IN":
            self.setStyleSheet(
                "background: #2b82ff;"
                "color: white;"
                "border: 2px solid #1c5bb8;"
                "border-radius: 12px;"
                "font-weight: 700;"
            )
        else:
            self.setStyleSheet(
                "background: #18a957;"
                "color: white;"
                "border: 2px solid #0f6d38;"
                "border-radius: 12px;"
                "font-weight: 800;"
                "letter-spacing: 1px;"
            )

    def _layout_ports(self):
        if self.kind == "IN":
            # выход справа
            self.output_port.move(self.width() - 14, self.height() // 2 - 6)
            self.output_port.show()
        else:
            # вход слева
            self.input_ports[0].move(2, self.height() // 2 - 6)
            self.input_ports[0].show()

    def set_ports_callback(self, callback):
        """callback(port_widget, gate_or_io)"""
        if self.kind == "IN":
            self.output_port.clicked.connect(lambda port, g=self: callback(port, g))
        else:
            self.input_ports[0].clicked.connect(lambda port, g=self: callback(port, g))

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
