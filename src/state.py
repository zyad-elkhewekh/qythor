import numpy as np
import control as ctrl
import operation as op

def fmt_amp(amp):
    if abs(amp.imag) < 1e-10:
        return f"{amp.real:.4f}"
    if abs(amp.real) < 1e-10:
        return f"{amp.imag:.4f}j"
    return f"{amp.real:.4f}+{amp.imag:.4f}j"

def format_state(psi):
    N = int(np.log2(len(psi)))
    terms = [f"{fmt_amp(amp)}|{i:0{N}b}>" for i, amp in enumerate(psi) if abs(amp) > 1e-10]
    terms = [f"{fmt_amp(amp)}|{i:0{N}b}>" for i, amp in enumerate(psi) if abs(amp) > 1e-10]
    return "+".join(terms)

def Measure(matrix, result):

    register = ctrl._get(matrix, "Measure")
    qubits = register["qubits"]
    k = len(qubits)
    psi = register["state"]
    N = int(np.log2(len(psi)))
    t = psi.reshape([2] * N)

    probs = np.abs(t) ** 2
    other_probs = tuple(i for i in range(N) if i not in qubits)
    marg = np.moveaxis(probs.sum(axis=other_probs), range(k), np.argsort(qubits)).reshape(-1)
    marg = marg / marg.sum()

    outcome = np.random.choice(2 ** k, p=marg)
    bits = f"{outcome:0{k}b}"

    idx = [slice(None)] * N
    for q,b in zip(qubits, bits):
        idx[q] = int(b)
    idx = tuple(idx)
    collapsed = np.zeros_like(t)
    collapsed[idx] = t[idx]
    psi[:] = [collapsed / np.linalg.norm(collapsed)].reshape(-1)

    ctrl.results[result] = bits
    print(f"{result.capitalize()} = {bits}")

def Apply(operationMatrix, operatedOnMatrix):
    reg = ctrl._get(operatedOnMatrix, "Apply")
    U = op.get_matrix(operationMatrix)
    qubits = reg["qubits"]
    k = len(qubits)
    if U.shape != (2 ** k, 2 ** k):
        raise ValueError(f"Apply: operation matrix {operationMatrix} has shape {U.shape}, expected {(2 ** k, 2 ** k)} for {k} qubits")
    if not np.allclose(U.conj().T @ U, np.eye(2 ** k)):
        raise ValueError(f"Apply: operation matrix {operationMatrix} is not unitary")

    psi = reg["state"]
    N = int(np.log2(len(psi)))
    out = np.tensordot(U.reshape([2] * 2 * k), psi.reshape([2] * N), axes=(list(range(k, 2 * k)), qubits))
    out = np.moveaxis(out, range(k), qubits)
    psi[:] = out.reshape(-1)

    if k == N:
        print(f"|{operatedOnMatrix}> = {format_state(psi)}")
    else:
        print(f"|{operatedOnMatrix}> applied; full state = {format_state(psi)}")