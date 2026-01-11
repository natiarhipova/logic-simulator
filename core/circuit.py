# core/circuit.py
from __future__ import annotations
from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple


def inputs_count(gate_type: str) -> int:
    return 1 if gate_type == "NOT" else 2


def eval_gate(gate_type: str, ins: List[int]) -> int:
    a = ins[0]
    b = ins[1] if len(ins) > 1 else 0

    if gate_type == "AND":
        return int(a & b)
    if gate_type == "OR":
        return int(a | b)
    if gate_type == "NOT":
        return int(1 - a)
    if gate_type == "XOR":
        return int(a ^ b)
    if gate_type == "NAND":
        return int(1 - (a & b))
    if gate_type == "NOR":
        return int(1 - (a | b))
    if gate_type == "XNOR":
        return int(1 - (a ^ b))

    raise ValueError(f"Unknown gate type: {gate_type}")


@dataclass
class Gate:
    node_id: str
    gate_type: str


class Circuit:
    def __init__(self):
        self.gates: Dict[str, Gate] = {}
        # connections[dst_gate][dst_input_index] = src (например "G1" или "IN:A")
        self.connections: Dict[str, Dict[int, str]] = {}
        self.output_node: Optional[str] = None

    def add_gate(self, node_id: str, gate_type: str):
        self.gates[node_id] = Gate(node_id=node_id, gate_type=gate_type)
        if node_id not in self.connections:
            self.connections[node_id] = {}

    def connect(self, src: str, dst_gate: str, dst_in_index: int):
        if dst_gate not in self.connections:
            self.connections[dst_gate] = {}
        self.connections[dst_gate][dst_in_index] = src

    def set_output(self, node_id: str):
        self.output_node = node_id

    def _topo_eval_node(
        self,
        node_id: str,
        row: Dict[str, int],
        memo: Dict[str, int],
        visiting: set,
        trace_gate_inputs: Dict[str, List[Optional[int]]],
        trace_node_out: Dict[str, int],
    ) -> int:
        if node_id.startswith("IN:"):
            name = node_id[3:]
            return int(row.get(name, 0))

        if node_id in memo:
            return memo[node_id]

        if node_id in visiting:
            raise ValueError("Обнаружен цикл в схеме (нельзя посчитать).")

        if node_id not in self.gates:
            raise ValueError(f"Unknown gate: {node_id}")

        visiting.add(node_id)

        gate = self.gates[node_id]
        n_in = inputs_count(gate.gate_type)

        # соберём входы (если вход не подключен — будет None)
        ins: List[Optional[int]] = [None] * n_in
        for i in range(n_in):
            src = self.connections.get(node_id, {}).get(i, None)
            if src is None:
                ins[i] = None
            else:
                ins[i] = self._topo_eval_node(
                    src, row, memo, visiting, trace_gate_inputs, trace_node_out
                )

        trace_gate_inputs[node_id] = ins[:]  # запоминаем как есть

        # если какие-то входы не подключены — считаем это ошибкой (потом мы это автоматизируем)
        if any(v is None for v in ins):
            missing = [str(i) for i, v in enumerate(ins) if v is None]
            raise ValueError(
                f"У вентиля {node_id} не подключены входы: {', '.join(missing)}"
            )

        out = eval_gate(gate.gate_type, [int(x) for x in ins])  # type: ignore
        memo[node_id] = out
        trace_node_out[node_id] = out
        visiting.remove(node_id)
        return out

    def evaluate_row(self, row: Dict[str, int]) -> int:
        if not self.output_node:
            raise ValueError("Не задан выход схемы.")
        memo: Dict[str, int] = {}
        visiting = set()
        trace_gate_inputs: Dict[str, List[Optional[int]]] = {}
        trace_node_out: Dict[str, int] = {}
        return self._topo_eval_node(
            self.output_node, row, memo, visiting, trace_gate_inputs, trace_node_out
        )

    def evaluate_row_with_trace(self, row: Dict[str, int]):
        """
        Возвращает:
        out_value: int
        node_out: dict[node_id] = out
        gate_in: dict[node_id] = [in0, in1] (или [in0] для NOT)
        """
        if not self.output_node:
            raise ValueError("Не задан выход схемы.")

        memo: Dict[str, int] = {}
        visiting = set()
        gate_in: Dict[str, List[Optional[int]]] = {}
        node_out: Dict[str, int] = {}

        out_value = self._topo_eval_node(
            self.output_node, row, memo, visiting, gate_in, node_out
        )
        return out_value, node_out, gate_in

    def evaluate_table(self, rows: List[Dict[str, int]]) -> List[int]:
        return [self.evaluate_row(r) for r in rows]

    def auto_fill_inputs(self, names: List[str]):
        """
        Автоподключение IN:A, IN:B, IN:C к тем входам вентилей,
        которые пока не подключены.
        """
        # соберём все "дырки" по порядку G1, G2, ...
        def gate_sort_key(gid: str):
            try:
                return int(gid[1:])
            except Exception:
                return 10**9

        holes: List[Tuple[str, int]] = []
        for gid in sorted(self.gates.keys(), key=gate_sort_key):
            gt = self.gates[gid].gate_type
            n_in = inputs_count(gt)
            for i in range(n_in):
                if self.connections.get(gid, {}).get(i) is None:
                    holes.append((gid, i))

        if len(holes) > len(names):
            raise ValueError(
                f"Нужно больше входов: свободных входов {len(holes)}, а доступно {len(names)} (A,B,C)."
            )

        for (gid, i), name in zip(holes, names):
            self.connect(f"IN:{name}", gid, i)

