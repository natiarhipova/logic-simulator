from core.circuit import Circuit

# Схема: OUT = XOR( AND(A,B), NOT(C) )
c = Circuit()

c.add_gate("G1", "AND")
c.add_gate("G2", "NOT")
c.add_gate("G3", "XOR")

c.connect("IN:A", "G1", 0)
c.connect("IN:B", "G1", 1)

c.connect("IN:C", "G2", 0)

c.connect("G1", "G3", 0)
c.connect("G2", "G3", 1)

c.set_output("G3")

rows = [
    {"A": 0, "B": 0, "C": 0},
    {"A": 0, "B": 1, "C": 0},
    {"A": 1, "B": 1, "C": 1},
]

print(c.evaluate_table(rows))
