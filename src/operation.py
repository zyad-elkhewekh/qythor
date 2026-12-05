import ast
import operator
import re
import numpy as np

_PHASE_RE = re.compile(r"^R\((.+)\)$")
_BIN_OPS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
}
_UNARY_OPS = {ast.UAdd: operator.pos, ast.USub: operator.neg}


def _eval_angle(node):
    if isinstance(node, ast.Expression):
        return _eval_angle(node.body)
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
        return float(node.value)
    if isinstance(node, ast.Name) and node.id.lower() == "pi":
        return float(np.pi)
    if isinstance(node, ast.UnaryOp) and type(node.op) in _UNARY_OPS:
        return _UNARY_OPS[type(node.op)](_eval_angle(node.operand))
    if isinstance(node, ast.BinOp) and type(node.op) in _BIN_OPS:
        return _BIN_OPS[type(node.op)](_eval_angle(node.left), _eval_angle(node.right))
    raise ValueError("invalid phase angle expression")


def _parse_phase_gate(name, who):
    """Build 2x2 phase-shift gate R(theta) = diag(1, e^(i*theta)) if name matches R(...)."""
    m = _PHASE_RE.fullmatch(name)
    if not m:
        return None
    expr = m.group(1).strip()
    if not expr:
        raise ValueError(f"{who}: empty angle in {name}")
    try:
        theta = _eval_angle(ast.parse(expr, mode="eval"))
    except Exception:
        raise ValueError(f"{who}: invalid phase angle in {name}") from None
    return np.array([[1, 0], [0, np.exp(1j * theta)]], dtype=complex)


def _fetch_op(name, who):
    import control
    if name in control.operators:
        return control.operators[name]
    phase = _parse_phase_gate(name, who)
    if phase is not None:
        return phase
    raise ValueError(f"{who}: unknown operator {name}")


def _store_op(result, value, who):
    import control
    if result in control.PREDEFINED_OPERATORS or _PHASE_RE.fullmatch(result):
        raise ValueError(f"{who}: cannot overwrite predefined operator {result}")
    control.operators[result] = value


def _is_register(obj):
    return isinstance(obj, dict) and "state" in obj


def Concat(result, matrix1, matrix2):
    a = _fetch_op(matrix1, "CONCAT")
    b = _fetch_op(matrix2, "CONCAT")
    if _is_register(a) or _is_register(b):
        raise ValueError("CONCAT: arguments must be operation matrices, not registers")

    a = np.asarray(a, dtype=complex)
    b = np.asarray(b, dtype=complex)
    if a.ndim != 2 or b.ndim != 2:
        raise ValueError("CONCAT: arguments must be 2D matrices")
    if a.shape[1] != b.shape[0]:
        raise ValueError(f"CONCAT: cannot multiply {a.shape} by {b.shape}")

    out = a @ b
    _store_op(result, out, "CONCAT")
    print(f"{result} = {matrix1} * {matrix2}  ({out.shape[0]}x{out.shape[1]})")
    print(np.round(out, 4))
    return result


def Tensor(result, matrix1, matrix2):
    a = _fetch_op(matrix1, "TENSOR")
    b = _fetch_op(matrix2, "TENSOR")
    if _is_register(a) or _is_register(b):
        raise ValueError("TENSOR: arguments must be operation matrices (use CONCAT for registers)")

    a = np.asarray(a, dtype=complex)
    b = np.asarray(b, dtype=complex)
    if a.ndim != 2 or b.ndim != 2:
        raise ValueError("TENSOR: arguments must be 2D matrices")

    out = np.kron(a, b)
    _store_op(result, out, "TENSOR")
    print(f"{result} = {matrix1} ⊗ {matrix2}  ({out.shape[0]}x{out.shape[1]})")
    return result


def Inverse(result, matrix):
    u = _fetch_op(matrix, "INVERSE")
    if _is_register(u):
        raise ValueError("INVERSE: argument must be an operation matrix, not a register")

    u = np.asarray(u, dtype=complex)
    if u.ndim != 2 or u.shape[0] != u.shape[1]:
        raise ValueError("INVERSE: matrix must be square")
    if not np.allclose(u.conj().T @ u, np.eye(u.shape[0])):
        raise ValueError("INVERSE: matrix is not unitary, so it is not a valid quantum operation")

    out = u.conj().T
    _store_op(result, out, "INVERSE")
    print(f"{result} = inverse({matrix})")
    return result


def get_matrix(name):
    m = _fetch_op(name, "APPLY")
    if _is_register(m):
        raise ValueError(f"APPLY: {name} is a register, not an operation matrix")
    return np.asarray(m, dtype=complex)