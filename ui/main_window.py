from PyQt6 import sip
from typing import Optional, List, Dict, Any

from PyQt6.QtWidgets import (
    QMainWindow, QWidget, QHBoxLayout, QVBoxLayout, QSplitter,
    QPushButton, QLabel, QFrame, QMessageBox
)
from PyQt6.QtCore import Qt

from ui.palette_panel import PalettePanel
from ui.canvas_view import CanvasView
from ui.tables_panel import TablesPanel
from ui.gate_item import GateItem
from ui.io_item import IOItem

from core.circuit import Circuit


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()

        self.setWindowTitle("Система моделирования логических вентилей - Архипова Наталья 06-452")
        self.setGeometry(200, 200, 1250, 740)

        # ---- Глобальная тёмная тема (чтобы текст везде был виден) ----
        self.setStyleSheet("""
            QMainWindow { background: #0b1220; }
            QWidget { color: #e5e7eb; }
            QLabel { color: #e5e7eb; }
            QPushButton { font-weight: 800; }
        """)

        central = QWidget()
        self.setCentralWidget(central)

        root = QHBoxLayout(central)
        root.setContentsMargins(10, 10, 10, 10)

        splitter = QSplitter(Qt.Orientation.Horizontal)
        root.addWidget(splitter)

        # ---------------- ЛЕВАЯ ПАНЕЛЬ: Палитра + Управление ----------------
        left_panel = QWidget()
        left_layout = QVBoxLayout(left_panel)
        left_layout.setContentsMargins(0, 0, 0, 0)
        left_layout.setSpacing(12)

        self.palette_panel = PalettePanel()
        left_layout.addWidget(self.palette_panel)

        left_layout.addWidget(self._build_control_panel())
        left_layout.addStretch(1)

        splitter.addWidget(left_panel)

        # ---------------- ЦЕНТР: Полотно ----------------
        self.canvas_view = CanvasView()
        splitter.addWidget(self.canvas_view)

        # ---------------- ПРАВО: Таблица истинности ----------------
        self.tables_panel = TablesPanel()
        splitter.addWidget(self.tables_panel)

        splitter.setSizes([300, 780, 340])

        # Подписываемся на клик по полотну
        self.canvas_view.on_canvas_clicked(self.add_gate_on_canvas)

        # Данные
        self.gates: List[GateItem] = []
        self.io_items: List[IOItem] = []
        self.gate_counter = 0
        self.out_counter = 0
        self.output_gate_id: Optional[str] = None

        # Режим соединений: когда ВКЛ — кликом по полотну элементы не добавляем
        self.connection_mode = True
        self._refresh_connection_button()

        # Кнопка расчёта
        self.tables_panel.calc_button.clicked.connect(self.calculate_outputs)

    # ------------------------------------------------------------------
    # UI: Панель управления
    # ------------------------------------------------------------------
    def _build_control_panel(self) -> QWidget:
        card = QFrame()
        card.setStyleSheet("""
            QFrame {
                background: #0f141b;
                border: 1px solid #1f2a37;
                border-radius: 14px;
            }
        """)
        lay = QVBoxLayout(card)
        lay.setContentsMargins(12, 12, 12, 12)
        lay.setSpacing(10)

        title = QLabel("Управление")
        title.setStyleSheet("color:#cbd5e1; font-weight:800; font-size:13px;")
        lay.addWidget(title)

        self.btn_connections = QPushButton("Режим соединений: ВКЛ")
        self.btn_connections.setCheckable(True)
        self.btn_connections.setChecked(True)
        self.btn_connections.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_connections.clicked.connect(self.toggle_connection_mode)
        self.btn_connections.setStyleSheet(self._btn_style(accent="#22c55e", toggle=True))
        lay.addWidget(self.btn_connections)

        self.btn_layout = QPushButton("Выровнять схему")
        self.btn_layout.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_layout.clicked.connect(self.auto_layout)
        self.btn_layout.setStyleSheet(self._btn_style(accent="#60a5fa"))
        lay.addWidget(self.btn_layout)

        self.btn_delete = QPushButton("Удалить (выходной / последний)")
        self.btn_delete.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_delete.clicked.connect(self.delete_selected_or_last)
        self.btn_delete.setStyleSheet(self._btn_style(accent="#ef4444"))
        lay.addWidget(self.btn_delete)

        self.btn_clear = QPushButton("Очистить всё")
        self.btn_clear.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_clear.clicked.connect(self.clear_all)
        self.btn_clear.setStyleSheet(self._btn_style(accent="#fb7185"))
        lay.addWidget(self.btn_clear)

        self.btn_refresh = QPushButton("Обновить таблицу по INPUT")
        self.btn_refresh.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_refresh.clicked.connect(self._sync_truth_table_inputs)
        self.btn_refresh.setStyleSheet(self._btn_style(accent="#a78bfa"))
        lay.addWidget(self.btn_refresh)

        return card

    def _btn_style(self, accent: str = "#3b82f6", toggle: bool = False) -> str:
        checked_bg = accent if toggle else "#162235"
        return f"""
            QPushButton {{
                background: #111827;
                color: #ffffff;
                border: 1px solid #233041;
                border-radius: 12px;
                padding: 10px 12px;
                font-weight: 800;
            }}
            QPushButton:hover {{
                border: 1px solid #415a77;
            }}
            QPushButton:checked {{
                background: {checked_bg};
                border: 1px solid {accent};
            }}
        """

    def toggle_connection_mode(self):
        self.connection_mode = bool(self.btn_connections.isChecked())
        self._refresh_connection_button()

    def _refresh_connection_button(self):
        if self.connection_mode:
            self.btn_connections.setText("Режим соединений: ВКЛ")
        else:
            self.btn_connections.setText("Режим соединений: ВЫКЛ")

    # ------------------------------------------------------------------
    # Добавление элементов на поле
    # ------------------------------------------------------------------
    def add_gate_on_canvas(self, x: int, y: int):
        # Если режим соединений включен — не добавляем элементы кликом по полотну
        if self.connection_mode:
            return

        item_type = self.palette_panel.get_selected_gate()
        if not item_type:
            return

        # --- INPUT ---
        if item_type == "INPUT":
            used = set()
            for it in self.io_items:
                if it is None or sip.isdeleted(it):
                    continue
                if getattr(it, "kind", None) == "IN":
                    used.add(it.name)

            next_name = None
            for name in ["A", "B", "C", "D", "E"]:
                if name not in used:
                    next_name = name
                    break

            if next_name is None:
                QMessageBox.warning(self, "Лимит входов", "Максимум 5 входов (A..E).")
                return

            io = IOItem(kind="IN", name=next_name, parent=self.canvas_view.canvas)
            io.move(x - io.width() // 2, y - io.height() // 2)
            io.show()

            self.canvas_view.connect_gate_ports(io)
            io.destroyed.connect(lambda: self.canvas_view.canvas.update())

            self.io_items.append(io)
            self._sync_truth_table_inputs()
            self.canvas_view.canvas.update()
            return

        # --- OUTPUT ---
        if item_type == "OUTPUT":
            self.out_counter += 1
            name = f"OUT{self.out_counter}"

            io = IOItem(kind="OUT", name=name, parent=self.canvas_view.canvas)
            io.move(x - io.width() // 2, y - io.height() // 2)
            io.show()

            self.canvas_view.connect_gate_ports(io)
            io.destroyed.connect(lambda: self.canvas_view.canvas.update())

            self.io_items.append(io)
            self.canvas_view.canvas.update()
            return

        # --- обычный вентиль ---
        gate_type = item_type
        self.gate_counter += 1
        node_id = f"G{self.gate_counter}"

        gate = GateItem(gate_type, node_id=node_id, parent=self.canvas_view.canvas)
        gate.move(x - gate.width() // 2, y - gate.height() // 2)
        gate.show()

        # если у GateItem есть сигнал выбора выхода — используем
        if hasattr(gate, "selected_as_output"):
            gate.selected_as_output.connect(self.set_output_gate)

        self.canvas_view.connect_gate_ports(gate)
        gate.destroyed.connect(lambda: self.canvas_view.canvas.update())

        self.gates.append(gate)
        self.canvas_view.canvas.update()

    # ------------------------------------------------------------------
    # Таблица: подстроить колонки под INPUT на поле
    # ------------------------------------------------------------------
    def _sync_truth_table_inputs(self):
        self.io_items = [it for it in self.io_items if it is not None and not sip.isdeleted(it)]
        inputs = [it for it in self.io_items if getattr(it, "kind", None) == "IN"]
        inputs.sort(key=lambda x: x.name)
        names = [it.name for it in inputs]
        if hasattr(self.tables_panel, "set_inputs"):
            self.tables_panel.set_inputs(names)

    # ------------------------------------------------------------------
    # Управление: удалить / очистить
    # ------------------------------------------------------------------
    def delete_selected_or_last(self):
        # 1) если выбран выходной вентиль — удаляем его
        if self.output_gate_id:
            for g in list(self.gates):
                if g and not sip.isdeleted(g) and getattr(g, "node_id", "") == self.output_gate_id:
                    g.deleteLater()
                    self.output_gate_id = None
                    self.canvas_view.canvas.update()
                    return

        # 2) иначе последний gate
        for g in reversed(self.gates):
            if g and not sip.isdeleted(g):
                g.deleteLater()
                self.canvas_view.canvas.update()
                return

        # 3) иначе последний io
        for it in reversed(self.io_items):
            if it and not sip.isdeleted(it):
                it.deleteLater()
                self._sync_truth_table_inputs()
                self.canvas_view.canvas.update()
                return

    def clear_all(self):
        self.canvas_view.canvas.wires.clear()

        for g in list(self.gates):
            try:
                if g and not sip.isdeleted(g):
                    g.deleteLater()
            except Exception:
                pass
        self.gates.clear()

        for it in list(self.io_items):
            try:
                if it and not sip.isdeleted(it):
                    it.deleteLater()
            except Exception:
                pass
        self.io_items.clear()

        self.gate_counter = 0
        self.out_counter = 0
        self.output_gate_id = None

        self._sync_truth_table_inputs()
        self.canvas_view.canvas.update()

    # ------------------------------------------------------------------
    # Автовыравнивание (OUTPUT больше не "убегает" вправо)
    # ------------------------------------------------------------------
    def _alive_nodes(self) -> List[Any]:
        nodes: List[Any] = []
        for it in self.io_items:
            if it and not sip.isdeleted(it) and it.parent() is not None:
                nodes.append(it)
        for g in self.gates:
            if g and not sip.isdeleted(g) and g.parent() is not None:
                nodes.append(g)
        return nodes

    def _build_graph(self):
        nodes = self._alive_nodes()
        graph: Dict[Any, List[Any]] = {n: [] for n in nodes}
        rev: Dict[Any, List[Any]] = {n: [] for n in nodes}

        for w in self.canvas_view.canvas.wires:
            if w.from_port is None or w.to_port is None:
                continue
            if sip.isdeleted(w.from_port) or sip.isdeleted(w.to_port):
                continue

            src = w.from_port.parent()
            dst = w.to_port.parent()
            if src in graph and dst in graph:
                graph[src].append(dst)
                rev[dst].append(src)

        return graph, rev

    def auto_layout(self):
        graph, rev = self._build_graph()
        if not graph:
            return

        levels: Dict[Any, int] = {}

        # INPUT -> уровень 0
        queue: List[Any] = []
        for n in graph.keys():
            if getattr(n, "kind", None) == "IN":
                levels[n] = 0
                queue.append(n)

        # если нет INPUT — стартуем с узлов без предков
        if not queue:
            for n in graph.keys():
                if len(rev.get(n, [])) == 0:
                    levels[n] = 0
                    queue.append(n)

        # BFS уровни
        while queue:
            cur = queue.pop(0)
            for nxt in graph[cur]:
                new_lvl = levels[cur] + 1
                if (nxt not in levels) or (levels[nxt] < new_lvl):
                    levels[nxt] = new_lvl
                    queue.append(nxt)

        # OUTPUT в последнюю колонку
        max_lvl = max(levels.values()) if levels else 0
        for n in graph.keys():
            if getattr(n, "kind", None) == "OUT":
                levels[n] = max_lvl + 1

        # группируем по уровням
        cols: Dict[int, List[Any]] = {}
        for node, lvl in levels.items():
            cols.setdefault(lvl, []).append(node)

        # сортировка внутри колонок
        def sk(n):
            if getattr(n, "kind", None) == "IN":
                return (0, getattr(n, "name", ""))
            if getattr(n, "kind", None) == "OUT":
                return (2, getattr(n, "name", ""))
            return (1, getattr(n, "node_id", ""))

        for lvl in cols:
            cols[lvl].sort(key=sk)

        levels_sorted = sorted(cols.keys())
        col_count = max(1, len(levels_sorted))

        canvas_w = self.canvas_view.canvas.width()
        canvas_h = self.canvas_view.canvas.height()

        LEFT_PAD = 70
        RIGHT_PAD = 70

        usable_w = max(220, canvas_w - LEFT_PAD - RIGHT_PAD)

        # динамический шаг по X + ограничения, чтобы не разъезжалось
        if col_count <= 1:
            x_step = 0
        else:
            x_step = usable_w // (col_count - 1)
            x_step = max(140, min(185, x_step))  # <-- компактнее, OUTPUT не убегает

        START_X = LEFT_PAD

        # по Y
        Y_STEP = 110
        MIN_TOP = 60

        for idx, lvl in enumerate(levels_sorted):
            items = cols[lvl]
            total_h = (len(items) - 1) * Y_STEP
            base_y = max(MIN_TOP, (canvas_h // 2) - (total_h // 2))

            x = START_X + idx * x_step
            for i, node in enumerate(items):
                y = base_y + i * Y_STEP
                node.move(x, y)

        self.canvas_view.canvas.update()

    # ------------------------------------------------------------------
    # Расчет
    # ------------------------------------------------------------------
    def calculate_outputs(self):
        try:
            self.gates = [g for g in self.gates if g is not None and not sip.isdeleted(g)]
            self.io_items = [it for it in self.io_items if it is not None and not sip.isdeleted(it)]

            self._sync_truth_table_inputs()

            rows = self.tables_panel.get_input_rows()

            # сброс подсветки проводов
            for w in self.canvas_view.canvas.wires:
                w.value = None

            # сброс портов вентилей
            for g in self.gates:
                if g is None or sip.isdeleted(g):
                    continue
                try:
                    for p in getattr(g, "input_ports", []):
                        p.set_value(None)
                    g.output_port.set_value(None)
                except Exception:
                    pass

            self.canvas_view.canvas.update()

            circuit = Circuit()

            # добавляем вентили
            for g in self.gates:
                if g is None or g.parent() is None:
                    continue
                circuit.add_gate(g.node_id, g.gate_type)

            if not circuit.gates:
                raise ValueError("На поле нет вентилей. Добавь хотя бы один вентиль.")

            # соединения
            for w in self.canvas_view.canvas.wires:
                if w.from_port is None or w.to_port is None:
                    continue
                if sip.isdeleted(w.from_port) or sip.isdeleted(w.to_port):
                    continue

                src_widget = w.from_port.parent()
                dst_widget = w.to_port.parent()
                if src_widget is None or dst_widget is None:
                    continue

                src_node = getattr(src_widget, "node_id", None)
                dst_node = getattr(dst_widget, "node_id", None)
                if src_node is None or dst_node is None:
                    continue

                circuit.connect(src_node, dst_node, w.to_port.index)

            # выход
            if self.output_gate_id and self.output_gate_id in circuit.gates:
                circuit.set_output(self.output_gate_id)
            else:
                # fallback: последний добавленный
                last = sorted(circuit.gates.keys(), key=lambda s: int(s[1:]))[-1]
                circuit.set_output(last)

            out_values = circuit.evaluate_table(rows)
            self.tables_panel.set_output_values(out_values)

            # подсветка по первой строке
            if rows and hasattr(circuit, "evaluate_row_with_trace"):
                out_value, node_out, gate_in = circuit.evaluate_row_with_trace(rows[0])

                for g in self.gates:
                    if g is None or sip.isdeleted(g) or g.parent() is None:
                        continue
                    nid = g.node_id
                    ins = gate_in.get(nid, [])
                    for i, p in enumerate(getattr(g, "input_ports", [])):
                        p.set_value(ins[i] if i < len(ins) else None)
                    try:
                        g.output_port.set_value(node_out.get(nid, None))
                    except Exception:
                        pass

                for w in self.canvas_view.canvas.wires:
                    try:
                        if w.from_port is None or sip.isdeleted(w.from_port):
                            continue
                        src = w.from_port.parent()
                        if src is None:
                            continue
                        nid = getattr(src, "node_id", None)
                        w.value = node_out.get(nid, None) if nid else None
                    except Exception:
                        pass

                self.canvas_view.canvas.update()

        except Exception as e:
            QMessageBox.warning(self, "Ошибка расчёта", str(e))

    def set_output_gate(self, node_id: str):
        self.output_gate_id = node_id
