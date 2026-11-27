#!/usr/bin/env python3
"""
QYTHOR - Quantum pYTHOn emulatOR
================================
A from-scratch quantum assembler + state-vector emulator (NumPy only,
no Qiskit / Cirq).

Layout of this file
  1. Gates              predefined matrices
  2. Parser             text line -> Instr          (Phase 1: assembler)
  3. Validator          static checks before running (Phase 1: validation)
  4. Emulator           executes Instr on state vectors (Phase 2)
  5. CLI                run a file, or interactive prompt

Conventions
  * Qubits are numbered from 0, LEFT to RIGHT, as in the written ket |q0 q1 q2>.
    So in |10>, qubit 0 is 1 and qubit 1 is 0.
  * A register of n qubits is a vector of 2**n complex amplitudes.
    Index i of the vector is the basis state whose bits are i in binary.
  * Gate matrices follow the book: kron(A, B) puts A on the left qubits.

Usage
  python qythor.py program.qy [--seed N] [--check]
  python qythor.py                      # interactive prompt
"""
from __future__ import annotations

import argparse
import math
import re
import sys
from dataclasses import dataclass
from functools import reduce

import numpy as np

MAX_QUBITS = 20       # largest register (2**20 amplitudes)
MAX_OP_QUBITS = 10    # largest operator matrix (1024 x 1024)
EPS = 1e-9


class QythorError(Exception):
    """Any assembler / validation / runtime error, optionally with a line number."""

    def __init__(self, msg: str, line: int | None = None):
        self.msg = msg
        self.line = line
        super().__init__(f"line {line}: {msg}" if line else msg)


# ---------------------------------------------------------------------------
# 1. GATES
# ---------------------------------------------------------------------------
_S2 = 1 / math.sqrt(2)

GATES: dict[str, np.ndarray] = {
    "I": np.eye(2, dtype=complex),
    "H": _S2 * np.array([[1, 1], [1, -1]], dtype=complex),
    "X": np.array([[0, 1], [1, 0]], dtype=complex),
    "Y": np.array([[0, -1j], [1j, 0]], dtype=complex),
    "Z": np.array([[1, 0], [0, -1]], dtype=complex),
    "CNOT": np.array([[1, 0, 0, 0],
                      [0, 1, 0, 0],
                      [0, 0, 0, 1],
                      [0, 0, 1, 0]], dtype=complex),
    "CZ": np.diag([1, 1, 1, -1]).astype(complex),
    "SWAP": np.array([[1, 0, 0, 0],
                      [0, 0, 1, 0],
                      [0, 1, 0, 0],
                      [0, 0, 0, 1]], dtype=complex),
}

R_RE = re.compile(r"^R\((.+)\)$")   # phase shift token, e.g. R(PI/4)


def phase_matrix(expr: str, line: int | None = None) -> np.ndarray:
    """R(theta) = [[1, 0], [0, e^(i*theta)]]. theta may use numbers, + - * / ( ) and pi."""
    e = expr.lower().strip()
    if "**" in e or not re.fullmatch(r"(?:\d+\.?\d*|\.\d+|pi|[+\-*/() ])+", e):
        raise QythorError(f"invalid phase expression '{expr}'", line)
    try:
        theta = float(eval(e, {"__builtins__": {}}, {"pi": math.pi}))
    except Exception:
        raise QythorError(f"invalid phase expression '{expr}'", line) from None
    return np.diag([1, np.exp(1j * theta)]).astype(complex)


# ---------------------------------------------------------------------------
# 2. PARSER
# ---------------------------------------------------------------------------
KEYWORDS = {"INITIALIZE", "INITIALIZER", "SELECT", "APPLY", "MEASURE", "SHOW", "IF"}
BINARY = {"CONCAT", "TENSOR", "INVERSE", "CONTROL"}
RESERVED = set(GATES) | KEYWORDS | BINARY | {"THEN", "ELSE"}
IDENT = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")
IF_RE = re.compile(r"^IF\s+(\w+)\s*==\s*\[?([01]+)\]?\s+THEN\s+(.+?)(?:\s+ELSE\s+(.+))?$", re.I)


@dataclass
class Instr:
    op: str          # INIT SELECT CONCAT TENSOR INVERSE CONTROL APPLY MEASURE SHOW IF
    args: list
    line: int
    text: str


def parse_line(raw: str, lineno: int = 0, in_branch: bool = False) -> Instr | None:
    """Parse one source line. Returns None for blank/comment lines."""
    text = re.split(r"[#;]", raw, maxsplit=1)[0].strip()
    if not text:
        return None
    toks = text.upper().split()          # the language is case-insensitive
    head = toks[0]

    def need(cond: bool, usage: str):
        if not cond:
            raise QythorError(f"syntax error, expected: {usage}", lineno)

    def ident(tok: str) -> str:
        if not IDENT.match(tok):
            raise QythorError(f"invalid name '{tok}'", lineno)
        return tok

    def integer(tok: str, what: str) -> int:
        if not re.fullmatch(r"\d+", tok):
            raise QythorError(f"{what} must be a non-negative integer, got '{tok}'", lineno)
        return int(tok)

    if in_branch and head not in ("APPLY", "SHOW"):
        raise QythorError("only APPLY and SHOW are allowed inside IF branches", lineno)

    if head == "IF":
        m = IF_RE.match(text)
        if not m:
            raise QythorError("syntax error, expected: IF RES == [bits] THEN <instr> [ELSE <instr>]", lineno)
        then = parse_line(m.group(3), lineno, in_branch=True)
        els = parse_line(m.group(4), lineno, in_branch=True) if m.group(4) else None
        return Instr("IF", [m.group(1).upper(), m.group(2), then, els], lineno, text)

    if head in ("INITIALIZE", "INITIALIZER"):
        need(len(toks) == 3, "INITIALIZE R n   or   INITIALIZE R [0101]")
        name, spec = ident(toks[1]), toks[2]
        if re.fullmatch(r"\d+", spec):
            args = [name, int(spec), None]
        elif re.fullmatch(r"\[[01]+\]", spec):
            args = [name, len(spec) - 2, spec[1:-1]]
        else:
            raise QythorError(f"bad initializer '{spec}': use a qubit count (2) or bits ([01])", lineno)
        return Instr("INIT", args, lineno, text)

    if head == "SELECT":
        need(len(toks) == 5, "SELECT S R start count")
        return Instr("SELECT", [ident(toks[1]), ident(toks[2]),
                                integer(toks[3], "start index"), integer(toks[4], "qubit count")],
                     lineno, text)

    if head == "APPLY":
        need(len(toks) == 3, "APPLY U R")
        return Instr("APPLY", [toks[1], ident(toks[2])], lineno, text)

    if head == "MEASURE":
        need(len(toks) == 3, "MEASURE R RES")
        return Instr("MEASURE", [ident(toks[1]), ident(toks[2])], lineno, text)

    if head == "SHOW":
        need(len(toks) == 2, "SHOW R")
        return Instr("SHOW", [ident(toks[1])], lineno, text)

    if len(toks) >= 3 and toks[1] in BINARY:
        kw = toks[1]
        name = ident(toks[0])
        if kw in ("CONCAT", "TENSOR"):
            return Instr(kw, [name] + toks[2:], lineno, text)
        need(len(toks) == 3, f"U {kw} A")
        return Instr(kw, [name, toks[2]], lineno, text)

    raise QythorError(f"unknown instruction '{head}'", lineno)


def parse_program(source: str) -> tuple[list[Instr], list[QythorError]]:
    instrs, errors = [], []
    for i, raw in enumerate(source.splitlines(), 1):
        try:
            ins = parse_line(raw, i)
        except QythorError as e:
            errors.append(e)
            continue
        if ins:
            instrs.append(ins)
    return instrs, errors


# ---------------------------------------------------------------------------
# 3. VALIDATOR  (static: tracks names and sizes, never touches amplitudes)
# ---------------------------------------------------------------------------
_LABEL = {"reg": "register", "op": "operator", "res": "measurement result"}


class Validator:
    def __init__(self):
        self.sym: dict[str, tuple[str, int]] = {
            g: ("op", int(math.log2(m.shape[0]))) for g, m in GATES.items()
        }

    def define(self, name: str, kind: str, size: int, line: int):
        if name in RESERVED:
            raise QythorError(f"'{name}' is a reserved word / predefined gate", line)
        old = self.sym.get(name)
        if old and old[0] != kind:
            raise QythorError(f"'{name}' is already used as a {_LABEL[old[0]]}", line)
        self.sym[name] = (kind, size)

    def get(self, name: str, kind: str, line: int) -> int:
        e = self.sym.get(name)
        if e is None:
            raise QythorError(f"{_LABEL[kind]} '{name}' is not defined", line)
        if e[0] != kind:
            raise QythorError(f"'{name}' is a {_LABEL[e[0]]}, expected a {_LABEL[kind]}", line)
        return e[1]

    def gate_size(self, token: str, line: int) -> int:
        if token in self.sym:
            return self.get(token, "op", line)
        m = R_RE.match(token)
        if m:
            phase_matrix(m.group(1), line)
            return 1
        raise QythorError(f"unknown operator '{token}'", line)

    def check(self, ins: Instr):
        op, a, ln = ins.op, ins.args, ins.line
        if op == "INIT":
            name, n, _ = a
            if not 1 <= n <= MAX_QUBITS:
                raise QythorError(f"qubit count must be between 1 and {MAX_QUBITS}, got {n}", ln)
            self.define(name, "reg", n, ln)
        elif op == "SELECT":
            s, r, start, m = a
            n = self.get(r, "reg", ln)
            if m < 1 or start + m > n:
                raise QythorError(
                    f"invalid qubit indices: cannot select {m} qubit(s) from index {start} "
                    f"of {r} ({n} qubit(s), valid indices 0..{n - 1})", ln)
            self.define(s, "reg", m, ln)
        elif op == "CONCAT":
            sizes = [self.gate_size(g, ln) for g in a[1:]]
            if len(set(sizes)) != 1:
                raise QythorError(f"CONCAT needs operators of the same size, got qubit counts {sizes}", ln)
            self.define(a[0], "op", sizes[0], ln)
        elif op == "TENSOR":
            total = sum(self.gate_size(g, ln) for g in a[1:])
            if total > MAX_OP_QUBITS:
                raise QythorError(f"operator would act on {total} qubits (max {MAX_OP_QUBITS})", ln)
            self.define(a[0], "op", total, ln)
        elif op == "INVERSE":
            self.define(a[0], "op", self.gate_size(a[1], ln), ln)
        elif op == "CONTROL":
            k = self.gate_size(a[1], ln) + 1
            if k > MAX_OP_QUBITS:
                raise QythorError(f"operator would act on {k} qubits (max {MAX_OP_QUBITS})", ln)
            self.define(a[0], "op", k, ln)
        elif op == "APPLY":
            k = self.gate_size(a[0], ln)
            n = self.get(a[1], "reg", ln)
            if k != n:
                raise QythorError(
                    f"size mismatch: operator {a[0]} acts on {k} qubit(s) but {a[1]} has {n}. "
                    f"Use TENSOR with I to widen it, or SELECT a sub-register", ln)
        elif op == "MEASURE":
            n = self.get(a[0], "reg", ln)
            self.define(a[1], "res", n, ln)
        elif op == "SHOW":
            if a[0] not in self.sym or self.sym[a[0]][0] == "op":
                raise QythorError(f"'{a[0]}' is not a register or measurement result", ln)
        elif op == "IF":
            name, bits, then, els = a
            w = self.get(name, "res", ln)
            if len(bits) != w:
                raise QythorError(f"{name} holds {w} bit(s) but compared with {len(bits)} bit(s) [{bits}]", ln)
            self.check(then)
            if els:
                self.check(els)


def validate_program(instrs: list[Instr]) -> list[QythorError]:
    v, errors = Validator(), []
    for ins in instrs:
        try:
            v.check(ins)
        except QythorError as e:
            errors.append(e)
    return errors


# ---------------------------------------------------------------------------
# 4. EMULATOR
# ---------------------------------------------------------------------------
def _num(x: float) -> str:
    return f"{x:.4f}".rstrip("0").rstrip(".")


def format_state(state: np.ndarray) -> str:
    """|00> or 0.5|00>+0.5|01>-0.5|10> ... (complex amplitudes shown as (a+bi))."""
    n = int(round(math.log2(len(state))))
    terms: list[tuple[str, str]] = []
    for idx, c in enumerate(state):
        if abs(c) < EPS:
            continue
        ket = f"|{idx:0{n}b}>"
        if abs(c.imag) < EPS:
            neg = c.real < 0
            coef = _num(abs(c.real))
            coef = "" if coef == "1" else coef
        elif abs(c.real) < EPS:
            neg, coef = c.imag < 0, _num(abs(c.imag)) + "i"
        else:
            neg = False
            coef = f"({_num(c.real)}{'+' if c.imag >= 0 else '-'}{_num(abs(c.imag))}i)"
        terms.append(("-" if neg else "+", coef + ket))
    out = ""
    for i, (sign, body) in enumerate(terms):
        out += ("-" if sign == "-" else ("" if i == 0 else "+")) + body
    return out


class Register:
    """The real state vector. Sub-registers (SELECT) are views into one of these."""

    def __init__(self, name: str, n: int, bits: str | None = None):
        self.name, self.n = name, n
        self.state = np.zeros(2 ** n, dtype=complex)
        self.state[int(bits, 2) if bits else 0] = 1.0


@dataclass
class QRef:
    """Qubits [start, start+count) of a Register."""
    reg: Register
    start: int
    count: int

    def _shape(self):
        d = 2 ** self.count
        a = 2 ** self.start
        b = 2 ** (self.reg.n - self.start - self.count)
        return a, d, b

    def apply(self, U: np.ndarray):
        """Equivalent to kron(I_a, U, I_b) @ state, without building that big matrix."""
        a, d, b = self._shape()
        s = self.reg.state.reshape(a, d, b)
        self.reg.state = np.einsum("ij,ajb->aib", U, s).reshape(-1)

    def measure(self, rng: np.random.Generator) -> str:
        """Sample these qubits by |amplitude|^2, collapse the register, return the bits."""
        a, d, b = self._shape()
        s = self.reg.state.reshape(a, d, b)
        probs = (np.abs(s) ** 2).sum(axis=(0, 2))
        probs = probs / probs.sum()
        k = int(rng.choice(d, p=probs))
        collapsed = np.zeros_like(s)
        collapsed[:, k, :] = s[:, k, :]
        collapsed /= np.linalg.norm(collapsed)
        self.reg.state = collapsed.reshape(-1)
        return format(k, f"0{self.count}b")


class Emulator:
    def __init__(self, seed: int | None = None, out=print):
        self.rng = np.random.default_rng(seed)
        self.out = out
        self.regs: dict[str, QRef] = {}
        self.ops: dict[str, np.ndarray] = dict(GATES)
        self.results: dict[str, str] = {}

    # -- helpers
    def gate(self, token: str) -> np.ndarray:
        if token in self.ops:
            return self.ops[token]
        m = R_RE.match(token)
        if m:
            return phase_matrix(m.group(1))
        raise QythorError(f"unknown operator '{token}'")

    def _print_state(self, ref: QRef):
        self.out(f"|{ref.reg.name}> = {format_state(ref.reg.state)}")

    def run(self, instrs: list[Instr]):
        for ins in instrs:
            self.execute(ins)

    def execute(self, ins: Instr):
        getattr(self, "_" + ins.op.lower())(*ins.args)

    # -- instructions
    def _init(self, name, n, bits):
        self.regs[name] = QRef(Register(name, n, bits), 0, n)
        self._print_state(self.regs[name])

    def _select(self, s, r, start, m):
        p = self.regs[r]
        self.regs[s] = QRef(p.reg, p.start + start, m)

    def _concat(self, name, *gates):
        """Series: gates act in the order written (first listed acts first)."""
        mats = [self.gate(g) for g in gates]
        self.ops[name] = reduce(lambda acc, m: m @ acc, mats[1:], mats[0])

    def _tensor(self, name, *gates):
        self.ops[name] = reduce(np.kron, [self.gate(g) for g in gates])

    def _inverse(self, name, g):
        self.ops[name] = self.gate(g).conj().T

    def _control(self, name, g):
        m = self.gate(g)
        d = m.shape[0]
        c = np.eye(2 * d, dtype=complex)
        c[d:, d:] = m
        self.ops[name] = c

    def _apply(self, g, r):
        ref = self.regs[r]
        ref.apply(self.gate(g))
        self._print_state(ref)

    def _measure(self, r, res):
        bits = self.regs[r].measure(self.rng)
        self.results[res] = bits
        self.out(f"{res.capitalize()} = {bits}")

    def _show(self, name):
        if name in self.regs:
            self._print_state(self.regs[name])
        else:
            self.out(f"{name.capitalize()} = {self.results[name]}")

    def _if(self, name, bits, then, els):
        if self.results[name] == bits:
            self.execute(then)
        elif els:
            self.execute(els)


def run_source(source: str, seed: int | None = None, out=print) -> Emulator:
    """Parse + validate the whole program, then execute it. Raises QythorError(s) on bad input."""
    instrs, errors = parse_program(source)
    errors += validate_program(instrs)
    if errors:
        errors.sort(key=lambda e: e.line or 0)
        raise QythorProgramError(errors)
    em = Emulator(seed, out)
    em.run(instrs)
    return em


class QythorProgramError(Exception):
    def __init__(self, errors: list[QythorError]):
        self.errors = errors
        super().__init__("\n".join(str(e) for e in errors))


# ---------------------------------------------------------------------------
# 5. CLI
# ---------------------------------------------------------------------------
def repl(seed: int | None):
    print("QYTHOR interactive prompt. Type 'exit' to quit.")
    v, em, n = Validator(), Emulator(seed), 0
    while True:
        try:
            line = input("qythor> ")
        except (EOFError, KeyboardInterrupt):
            print()
            return
        if line.strip().lower() in ("exit", "quit"):
            return
        n += 1
        try:
            ins = parse_line(line, n)
            if ins:
                v.check(ins)
                em.execute(ins)
        except QythorError as e:
            print(f"error: {e.msg}")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="QYTHOR quantum assembler + emulator")
    ap.add_argument("file", nargs="?", help="assembly program (omit for interactive prompt)")
    ap.add_argument("--seed", type=int, help="random seed for reproducible measurements")
    ap.add_argument("--check", action="store_true", help="only parse and validate")
    args = ap.parse_args(argv)

    if not args.file:
        repl(args.seed)
        return 0
    with open(args.file, encoding="utf-8") as f:
        source = f.read()
    try:
        if args.check:
            instrs, errors = parse_program(source)
            errors += validate_program(instrs)
            if errors:
                raise QythorProgramError(sorted(errors, key=lambda e: e.line or 0))
            print("OK: program is valid")
        else:
            run_source(source, args.seed)
    except QythorProgramError as e:
        for err in e.errors:
            print(f"error: {err}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
