"""Run with:  python -m pytest -q   (or just: python test_qythor.py)"""
import numpy as np
from qythor import run_source, QythorProgramError, GATES, format_state


def run(src, seed=0):
    lines = []
    run_source(src, seed, out=lines.append)
    return lines


def errors(src):
    try:
        run_source(src)
    except QythorProgramError as e:
        return [str(x) for x in e.errors]
    return []


def test_project_sample():
    out = run("INITIALIZER R 2\nU TENSOR H H\nAPPLY U R\nMEASURE R RES")
    assert out[0] == "|R> = |00>"
    assert out[1] == "|R> = 0.5|00>+0.5|01>+0.5|10>+0.5|11>"
    assert out[2].startswith("Res = ") and out[2][-2:] in ("00", "01", "10", "11")


def test_gates_are_unitary():
    for name, m in GATES.items():
        assert np.allclose(m @ m.conj().T, np.eye(len(m))), name


def test_x_flips():
    assert run("INITIALIZE R 1\nAPPLY X R")[-1] == "|R> = |1>"


def test_hh_is_identity_and_concat_order():
    assert run("INITIALIZE R 1\nU CONCAT H H\nAPPLY U R")[-1] == "|R> = |0>"
    # X then Z on |0>: |0> -> |1> -> -|1>. Reverse order would give |1>.
    assert run("INITIALIZE R 1\nU CONCAT X Z\nAPPLY U R")[-1] == "|R> = -|1>"


def test_inverse_undoes_gate():
    out = run("INITIALIZE R 1\nAPPLY H R\nU INVERSE H\nAPPLY U R")
    assert out[-1] == "|R> = |0>"
    out = run("INITIALIZE R 1\nAPPLY H R\nP CONCAT R(PI/3)\nQ INVERSE P\nAPPLY P R\nAPPLY Q R")
    assert out[-1] == out[1]


def test_bell_state_and_correlated_measurement():
    base = "INITIALIZE Q 2\nU TENSOR H I\nAPPLY U Q\nAPPLY CNOT Q\n"
    assert run(base)[-1] == "|Q> = 0.7071|00>+0.7071|11>"
    seen = set()
    for seed in range(40):
        seen.add(run(base + "MEASURE Q RES", seed)[-1])
    assert seen == {"Res = 00", "Res = 11"}


def test_select_targets_correct_qubit():
    assert run("INITIALIZE R 3\nSELECT S R 1 1\nAPPLY X S")[-1] == "|R> = |010>"
    assert run("INITIALIZE R 3\nSELECT S R 1 2\nU TENSOR X I\nAPPLY U S")[-1] == "|R> = |010>"


def test_partial_measurement_collapses_rest():
    src = ("INITIALIZE Q 2\nU TENSOR H I\nAPPLY U Q\nAPPLY CNOT Q\n"
           "SELECT A Q 0 1\nMEASURE A M\nSHOW Q\n")
    for seed in range(20):
        out = run(src, seed)
        bit = out[-2][-1]
        assert out[-1] == f"|Q> = |{bit}{bit}>"


def test_controlled_op():
    assert run("INITIALIZE R [10]\nCX CONTROL X\nAPPLY CX R")[-1] == "|R> = |11>"
    assert run("INITIALIZE R [01]\nCX CONTROL X\nAPPLY CX R")[-1] == "|R> = |01>"


def test_if_branches():
    assert run("INITIALIZE R [1]\nMEASURE R M\nIF M == [1] THEN APPLY X R ELSE APPLY H R")[-1] == "|R> = |0>"
    assert run("INITIALIZE R [0]\nMEASURE R M\nIF M == [1] THEN APPLY X R ELSE APPLY X R")[-1] == "|R> = |1>"


def test_measurement_statistics():
    ones = sum(run("INITIALIZE R 1\nAPPLY H R\nMEASURE R M", s)[-1] == "M = 1" for s in range(2000))
    assert 900 < ones < 1100


def test_configurable_qubits():
    out = run("INITIALIZE R 6\nU TENSOR H H H H H H\nAPPLY U R")
    assert out[0] == "|R> = |000000>"
    assert out[1].count("|") == 64 + 1  # 64 kets + the "|R>" label


def test_validator_catches_errors():
    assert any("size mismatch" in e for e in errors("INITIALIZE R 2\nAPPLY H R"))
    assert any("invalid qubit indices" in e for e in errors("INITIALIZE R 2\nSELECT S R 1 5"))
    assert any("unknown operator" in e for e in errors("INITIALIZE R 1\nAPPLY FOO R"))
    assert any("not defined" in e for e in errors("MEASURE Q RES"))
    assert any("unknown instruction" in e for e in errors("FLY R"))
    assert any("bit(s)" in e for e in errors("INITIALIZE R 2\nMEASURE R M\nIF M == [1] THEN APPLY X R"))
    assert any("reserved" in e for e in errors("INITIALIZE H 2"))


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
            print("ok ", name)
