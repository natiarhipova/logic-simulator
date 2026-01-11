from PyQt6.QtWidgets import QFrame
from PyQt6.QtCore import Qt, pyqtSignal


class PortWidget(QFrame):
    clicked = pyqtSignal(object)  # self

    def __init__(self, kind: str, index: int, parent=None):
        super().__init__(parent)
        self.kind = kind  # "in" / "out"
        self.index = index

        self.setFixedSize(14, 14)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)

        self._selected = False
        self.value = None  # None / 0 / 1

        # Tooltip
        if self.kind == "in":
            self.setToolTip(f"Вход {self.index + 1}")
        else:
            self.setToolTip("Выход")

        self._apply_style()

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.clicked.emit(self)
            event.accept()
            return
        super().mousePressEvent(event)

    def set_selected(self, value: bool):
        self._selected = value
        self._apply_style()

    def set_value(self, v):
        if v is None:
            self.value = None
        else:
            self.value = 1 if int(v) else 0
        self._apply_style()

    def _apply_style(self):
        # Цвет по значению
        if self.value is None:
            bg = "#0f172a"          # темно-синий
            ring = "#334155"        # серо-синий
        elif self.value == 0:
            bg = "#111827"          # темно-серый
            ring = "#64748b"        # серый
        else:
            bg = "#16a34a"          # зеленый
            ring = "#22c55e"        # ярче

        # Подсветка выбранного порта
        if self._selected:
            ring = "#f59e0b"        # янтарный

        self.setStyleSheet(f"""
            QFrame {{
                background: {bg};
                border: 2px solid {ring};
                border-radius: 7px;
            }}
        """)
