import numpy as np


def _fetch(name, who):
    import control  #
    if name not in control.variables:
        raise ValueError(f"{who}: unknown variable {name}")
    return control.variables[name]


def _store(name, value):
    import control
    control.variables[name] = value


def _is_register(obj):
    return isinstance(obj, dict) and "state" in obj


def _is_full(reg):
    n = len(reg["qubits"])
    return reg["qubits"] == list(range(n)) and len(reg["state"]) == 2 ** n


def Concat(result, matrix1, matrix2):

    r1 = _fetch(matrix1, "CONCAT")
    r2 = _fetch(matrix2, "CONCAT")
    if not (_is_register(r1) and _is_register(r2)):
        raise ValueError("CONCAT: both arguments must be quantum registers")
    if not (_is_full(r1) and _is_full(r2)):
        raise ValueError("CONCAT: cannot concatenate a SELECTed slice (it shares state with its source register)")

    state = np.kron(r1["state"], r2["state"])
    n = len(r1["qubits"]) + len(r2["qubits"])
    bits = r1["bits"] + r2["bits"]

    _store(result, {"state": state, "qubits": list(range(n)), "bits": bits})
    print(f"|{result}> = |{bits}>")
    return result


def Tensor(result, matrix1, matrix2):
    a = _fetch(matrix1, "TENSOR")
    b = _fetch(matrix2, "TENSOR")
    if _is_register(a) or _is_register(b):
        raise ValueError("TENSOR: arguments must be operation matrices (use CONCAT for registers)")

    a = np.asarray(a, dtype=complex)
    b = np.asarray(b, dtype=complex)
    if a.ndim != 2 or b.ndim != 2:
        raise ValueError("TENSOR: arguments must be 2D matrices")

    out = np.kron(a, b)
    _store(result, out)
    print(f"{result} = {matrix1} ⊗ {matrix2}  ({out.shape[0]}x{out.shape[1]})")
    return result


def Inverse(result, matrix):
    u = _fetch(matrix, "INVERSE")
    if _is_register(u):
        raise ValueError("INVERSE: argument must be an operation matrix, not a register")

    u = np.asarray(u, dtype=complex)
    if u.ndim != 2 or u.shape[0] != u.shape[1]:
        raise ValueError("INVERSE: matrix must be square")
    if not np.allclose(u.conj().T @ u, np.eye(u.shape[0])):
        raise ValueError("INVERSE: matrix is not unitary, so it is not a valid quantum operation")

    out = u.conj().T
    _store(result, out)
    print(f"{result} = inverse({matrix})")
    return result
def get_matrix(name):
    m = _fetch(name, "APPLY")
    if _is_register(m):
        raise ValueError(f"APPLY: {name} is a register, not an operation matrix")
    return np.asarray(m, dtype=complex)