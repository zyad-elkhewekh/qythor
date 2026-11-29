import numpy as np
import re

class QState:
    """owns the one full state vector (length 2^n). maybe is best practice to use it instead of dangling state"""

    def __init__(self, n, basis_index=0):
        self.n = n
        self.vec = np.zeros(2 ** n, dtype=complex)
        self.vec[basis_index] = 1


operators = {
    "H": np.array([[1, 1], [1, -1]], dtype=complex) / np.sqrt(2), # hadamard
    "CNOT": np.array([[1,0,0,0],[0,1,0,0],[0,0,0,1],[0,0,1,0]], dtype=complex),
    "I": np.eye(2, dtype=complex),
    "T": np.array([[1, 0], [0, np.exp(1j * np.pi / 4)]], dtype=complex), # phase shift 45
    "S": np.array([[1, 0], [0, np.exp(1j * np.pi / 2)]], dtype=complex), # phase shift 90
    "Z": np.array([[1, 0], [0, -1]], dtype=complex), # technically phase shift 180
    "Y": np.array([[0, np.exp(-1j)], [np.exp(1j), 0]], dtype=complex),
    "X": np.array([[0, 1], [1, 0]], dtype=complex), # not
}

variables = {}   # register name -> register dict
results = {}     # measurement name -> bit string, e.g. results["RES"] = "10"

def _get(name, who): # to find register from created ones
    if name not in variables:
        raise ValueError(f"{who}: unknown register {name}")
    return variables[name]

def _get_op(name, who):
    if name not in operators:
        raise ValueError(f"{who}: unknown operator {name}")
    return operators[name]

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

# def not_ready(name): # courtesy of dr.Ahmed Salah :)
#     def stub(args):
#         raise NotImplementedError(f"{name} is not implemented yet")
#     return stub

def parse_if(line, run):
    m = re.fullmatch(r"IF\s+(.+?)\s+THEN\s+(.+?)(?:\s+ELSE\s+(.+))?",
                     line.strip(), re.IGNORECASE)
    if not m:
        raise ValueError("IF: expected  IF <cond> THEN <instr> [ELSE <instr>]")
    cond, if_body, else_body = m.groups()
    CONDITIONAL(evaluate(cond), if_body, else_body, run)

def evaluate(cond):  # RES == [10]   or   RES != [10]
    m = re.fullmatch(r"\(?\s*(\w+)\s*(==|!=)\s*\[([01]+)\]\s*\)?", cond.strip())
    if not m:
        raise ValueError(f"bad condition: {cond}")
    name, op, bits = m.groups()
    if name not in results:
        raise ValueError(f"{name} has not been measured yet")
    if len(bits) != len(results[name]):
        raise ValueError(f"{name} has {len(results[name])} bit(s), compared to [{bits}]")
    return (results[name] == bits) == (op == "==")

def CONDITIONAL(condition, ifBody, elseBody, run):
    body = ifBody if condition else elseBody
    if body:
        run(body)


# ==================================== DEBUGGING / TESTING ====================================
# run this file and see the string of qubits how its initialized, the state vector and its difference from the qubits
# and the slice and how it doesnt change the original state not even in size
# R = INITIALIZE('R', 4, "1101")
# S = SELECT('S', 'R', 1, 2)
# print(S)
# print(R)