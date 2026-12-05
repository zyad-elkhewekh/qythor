import numpy as np
import re

operators = {
    "H": np.array([[1, 1], [1, -1]], dtype=complex) / np.sqrt(2), # hadamard
    "CNOT": np.array([[1,0,0,0],[0,1,0,0],[0,0,0,1],[0,0,1,0]], dtype=complex),
    "I": np.eye(2, dtype=complex),
    "T": np.array([[1, 0], [0, np.exp(1j * np.pi / 4)]], dtype=complex), # phase shift 45
    "S": np.array([[1, 0], [0, np.exp(1j * np.pi / 2)]], dtype=complex), # phase shift 90
    "Z": np.array([[1, 0], [0, -1]], dtype=complex), # technically phase shift 180
    "Y": np.array([[0, -1j], [1j, 0]], dtype=complex),
    "X": np.array([[0, 1], [1, 0]], dtype=complex), # not
}

PREDEFINED_OPERATORS = frozenset(operators)

variables = {}   # register name -> register dict
results = {}     # measurement name -> bit string, e.g. results["RES"] = "10"


def reset():
    """Clear registers, measurement results, and user-defined operators."""
    variables.clear()
    results.clear()
    for name in list(operators):
        if name not in PREDEFINED_OPERATORS:
            del operators[name]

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


def parse_if(line, run):
    m = re.fullmatch(r"IF\s+(.+?)\s+THEN\s+(.+?)(?:\s+ELSE\s+(.+))?",
                     line.strip(), re.IGNORECASE)
    if not m:
        raise ValueError("IF: expected  IF <cond> THEN <instr> [ELSE <instr>]")
    cond, if_body, else_body = m.groups()
    CONDITIONAL(evaluate(cond), if_body, else_body, run)

def evaluate(cond):  # RES == [10]   or   RES != [10]
    stripped = cond.strip()
    if stripped.startswith("(") != stripped.endswith(")"):
        raise ValueError(f"bad condition: {cond}")
    if stripped.startswith("("):
        stripped = stripped[1:-1].strip()
    m = re.fullmatch(r"(\w+)\s*(==|!=)\s*\[([01]+)\]", stripped)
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