from itertools import product
from typing import List, Dict, Optional

from PyQt6.QtWidgets import QWidget, QVBoxLayout, QLabel, QTableWidget, QTableWidgetItem, QPushButton
from PyQt6.QtCore import Qt


class TablesPanel(QWidget):
    def __init__(self):
        super().__init__()

        self._input_names: List[str] = []
        self._rows_count: int = 4

        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 10, 10, 10)
        layout.setSpacing(10)

        title = QLabel("Таблица истинности")
        title.setStyleSheet("font-weight: 800; font-size: 14px; color:#e5e7eb;")
        layout.addWidget(title)

        self.truth_table = QTableWidget(0, 0)
        self.truth_table.setAlternatingRowColors(True)
        self.truth_table.setShowGrid(True)
        self.truth_table.setCornerButtonEnabled(False)

        # ВАЖНО: стиль включает фон QHeaderView (убирает белую полосу под t1..tN)
        self.truth_table.setStyleSheet("""
            QTableWidget {
                background: #0b1220;
                color: #e5e7eb;
                gridline-color: #1f2a37;
                border: 1px solid #1f2a37;
                border-radius: 12px;
                selection-background-color: #1d4ed8;
                selection-color: #ffffff;
                alternate-background-color: #0f172a;
            }
            QTableWidget::item {
                padding: 6px;
            }

            /* Верхний левый угол (кнопка в углу) */
            QTableCornerButton::section {
                background: #0f172a;
                border: 1px solid #1f2a37;
            }

            /* Заголовки: секции */
            QHeaderView::section {
                background: #0f172a;
                color: #ffffff;
                font-weight: 800;
                border: 1px solid #1f2a37;
                padding: 6px;
            }

            /* Заголовки: фон НЕсекционных областей (именно он был белым) */
            QHeaderView {
                background: #0f172a;
            }

            /* Скроллбар (чтобы не выбивался белым) */
            QScrollBar:vertical {
                background: #0b1220;
                width: 10px;
                margin: 2px;
            }
            QScrollBar::handle:vertical {
                background: #1f2a37;
                min-height: 30px;
                border-radius: 5px;
            }
            QScrollBar::handle:vertical:hover {
                background: #334155;
            }
            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
                height: 0px;
            }
            QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {
                background: transparent;
            }
        """)

        # Чуть более “панельный” вид
        self.truth_table.horizontalHeader().setStretchLastSection(True)
        self.truth_table.verticalHeader().setDefaultSectionSize(34)

        layout.addWidget(self.truth_table)

        self.calc_button = QPushButton("Рассчитать")
        self.calc_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.calc_button.setStyleSheet("""
            QPushButton {
                background: #2563eb;
                color: white;
                border: none;
                border-radius: 14px;
                padding: 12px 14px;
                font-weight: 900;
            }
            QPushButton:hover { background: #1d4ed8; }
            QPushButton:pressed { background: #1e40af; }
        """)
        layout.addWidget(self.calc_button)

        # безопасный старт
        self.set_inputs(["A", "B"], rows_count=4)

    def set_inputs(self, input_names: List[str], rows_count: Optional[int] = None):
        """
        Перестраивает таблицу под заданные входы.
        Если rows_count не задан — ставим 2^n строк (полная таблица истинности).
        """
        self._input_names = list(input_names)

        if rows_count is None:
            n = len(self._input_names)
            self._rows_count = max(1, 2 ** n)
        else:
            self._rows_count = int(rows_count)

        cols = self._input_names + ["OUT"]

        self.truth_table.setRowCount(self._rows_count)
        self.truth_table.setColumnCount(len(cols))
        self.truth_table.setHorizontalHeaderLabels(cols)
        self.truth_table.setVerticalHeaderLabels([f"t{i+1}" for i in range(self._rows_count)])

        # Комбинации для входов (полная таблица)
        if rows_count is None and self._input_names:
            combos = list(product([0, 1], repeat=len(self._input_names)))
            for r in range(self._rows_count):
                comb = combos[r]
                for c, v in enumerate(comb):
                    it = QTableWidgetItem(str(int(v)))
                    it.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                    self.truth_table.setItem(r, c, it)

        # OUT по умолчанию 0
        out_col = len(cols) - 1
        for r in range(self._rows_count):
            it = QTableWidgetItem("0")
            it.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            self.truth_table.setItem(r, out_col, it)

        self.truth_table.resizeColumnsToContents()

    def get_input_rows(self) -> List[Dict[str, int]]:
        """Считывает входные значения из таблицы. OUT не читаем."""
        rows: List[Dict[str, int]] = []
        for r in range(self.truth_table.rowCount()):
            row_data: Dict[str, int] = {}
            for c, name in enumerate(self._input_names):
                item = self.truth_table.item(r, c)
                text = item.text().strip() if item else ""
                if text == "":
                    val = 0
                else:
                    val = int(text)
                    if val not in (0, 1):
                        raise ValueError(f"Только 0/1. Ошибка: строка t{r+1}, столбец {name}")
                row_data[name] = val
            rows.append(row_data)
        return rows

    def set_output_values(self, values: List[int]):
        """Записывает OUT в последний столбец."""
        out_col = len(self._input_names)
        for r, v in enumerate(values):
            if r >= self.truth_table.rowCount():
                break
            it = QTableWidgetItem(str(int(v)))
            it.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            self.truth_table.setItem(r, out_col, it)
