import numpy as np
import re
import operation as op
import state as st

class QState:
    """owns the one full state vector (length 2^n). maybe is best practice to use it instead of dangling state"""

    def __init__(self, n, basis_index=0):
        self.n = n
        self.vec = np.zeros(2 ** n, dtype=complex)
        self.vec[basis_index] = 1


variables = {}

def _get(name, who): # to find register from created ones
    if name not in variables:
        raise ValueError(f"{who}: unknown register {name}")
    return variables[name]


def INITIALIZE(var, capacity=8, vals=None):
    qubits = vals if vals is not None else "0" * capacity
    state = np.zeros(2 ** len(qubits), dtype=complex)
    state[int(qubits, 2)] = 1

    print(f"|{var}> = |{qubits}>") # display only
    
    register = {"state": state, "qubits": list(range(len(qubits))), "bits": qubits}
    variables[var] = register
    return register

def SELECT(var, source, n, m):
    register = _get(source, "SELECT")
    qubits = register["qubits"]
    try:
        n, m = int(n), int(m)
    except (TypeError, ValueError):
        raise ValueError("SELECT: n and m must be integers")
    if n < 0 or m < 1 or n + m > len(qubits):
        raise ValueError(f"SELECT: slice [{n}, {n + m}) is outside a {len(qubits)}-qubit register")
    indices = qubits[n:n + m]
    bits = register["bits"][n:n + m]
    variables[var] = {"state": register["state"], "qubits": indices, "bits": bits}
    print(f"|{var}> = |{bits}>")


# =====================================================
#variables = {}   # register name -> register dict
results = {}     # measurement name -> bit string, e.g. results["RES"] = "10"

def do_initialize(args): # INITIALIZE R | INITIALIZE R 2 | INITIALIZE R [1101]
    var = args[0]
    if len(args) == 1:
        variables[var] = INITIALIZE(var)
    elif args[1].startswith("["):
        variables[var] = INITIALIZE(var, vals=args[1].strip("[]"))
    else:
        variables[var] = INITIALIZE(var, int(args[1]))

def do_select(args): # SELECT S R n m
    var, src, n, m = args
    variables[var] = SELECT(var, variables[src], int(n), int(m))

def not_ready(name): # courtesy of dr.Ahmed Salah :)
    def stub(args):
        raise NotImplementedError(f"{name} is not implemented yet")
    return stub

INSTRUCTIONS = {
    "INITIALIZE": do_initialize,
    "SELECT": do_select,
    **{k: not_ready(k) for k in ("APPLY", "TENSOR", "CONCAT", "INVERSE", "MEASURE")},
}

def execute(line):
    line = line.strip()
    if line.startswith("IF "):
        return parse_if(line)
    op, *args = line.split()
    if op not in INSTRUCTIONS:
        raise ValueError(f"unknown instruction: {op}")
    INSTRUCTIONS[op](args)

def parse_if(line):
    m = re.fullmatch(r"IF\s+(.+?)\s+THEN\s+(.+?)(?:\s+ELSE\s+(.+))?", line.strip())
    if not m:
        raise ValueError("IF: expected  IF <cond> THEN <instr> [ELSE <instr>]")
    cond, if_body, else_body = m.groups()
    CONDITIONAL(evaluate(cond), if_body, else_body)

def evaluate(cond):                       # RES == [10]   or   RES != [10]
    m = re.fullmatch(r"\(?\s*(\w+)\s*(==|!=)\s*\[([01]+)\]\s*\)?", cond.strip())
    if not m:
        raise ValueError(f"bad condition: {cond}")
    name, op, bits = m.groups()
    if name not in results:
        raise ValueError(f"{name} has not been measured yet")
    return (results[name] == bits) == (op == "==")

def CONDITIONAL(condition, ifBody, elseBody):
    body = ifBody if condition else elseBody
    if body:
        execute(body)


# ==================================== DEBUGGING / TESTING ====================================
# run this file and see the string of qubits how its initialized, the state vector and its difference from the qubits
# and the slice and how it doesnt change the original state not even in size
R = INITIALIZE('R', 4, "1101")
S = SELECT('S', 'R', 1, 2)
print(S)
print(R)