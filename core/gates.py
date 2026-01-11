from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List


@dataclass(frozen=True)
class GateSpec:
    name: str
    inputs_count: int


# Описания вентилей (сколько входов)
GATE_SPECS: Dict[str, GateSpec] = {
    "AND": GateSpec("AND", 2),
    "OR": GateSpec("OR", 2),
    "XOR": GateSpec("XOR", 2),
    "NAND": GateSpec("NAND", 2),
    "NOR": GateSpec("NOR", 2),
    "XNOR": GateSpec("XNOR", 2),
    "NOT": GateSpec("NOT", 1),
}


def _to_bit(x) -> int:
    """Приводим значение к 0/1."""
    return 1 if bool(int(x)) else 0


def eval_gate(gate_type: str, inputs: List[int]) -> int:
    """Вычисляет выход вентиля по его входам."""
    gate_type = gate_type.upper().strip()
    if gate_type not in GATE_SPECS:
        raise ValueError(f"Неизвестный вентиль: {gate_type}")

    spec = GATE_SPECS[gate_type]
    if len(inputs) != spec.inputs_count:
        raise ValueError(
            f"{gate_type}: ожидалось входов {spec.inputs_count}, получено {len(inputs)}"
        )

    a = _to_bit(inputs[0])
    b = _to_bit(inputs[1]) if spec.inputs_count == 2 else None

    if gate_type == "AND":
        return a & b
    if gate_type == "OR":
        return a | b
    if gate_type == "XOR":
        return a ^ b
    if gate_type == "NAND":
        return 1 - (a & b)
    if gate_type == "NOR":
        return 1 - (a | b)
    if gate_type == "XNOR":
        return 1 - (a ^ b)
    if gate_type == "NOT":
        return 1 - a

    # на всякий случай
    raise ValueError(f"Вентиль не реализован: {gate_type}")
