# QYTHOR

**Quantum pYTHOn emulatOR** — a from-scratch Quantum Computer Assembler and State-Vector Emulator written in Python with NumPy, following Chapter 7 of *Quantum Computing for Computer Scientists*.

## Features

- **Quantum Assembler (`src/assembler.py`)**:
  - Register allocation and initialization: `INITIALIZE <register> [<size>] [<bits>]` (1–20 qubits, default 8).
  - Sub-register slicing (including nested slices): `SELECT <subregister> <register> <start> <length>`.
  - Operator combinators: `CONCAT` (sequential composition), `TENSOR` (Kronecker product), `INVERSE` (conjugate transpose / adjoint).
  - Unitary gate application: `APPLY <operator> <register>`.
  - Born-rule quantum measurement with state collapse: `MEASURE <register> <result>`.
  - Classical conditional branching: `IF <result> == [<bits>] THEN <instruction> [ELSE <instruction>]` (also supports `!=`).
  - Input validation for unknown instructions, invalid operand counts/types, invalid register/operator names, out-of-bounds qubit indices, non-unitary matrices, and dimension mismatches.
- **Quantum Emulator (`src/control.py`, `src/operation.py`, `src/state.py`)**:
  - Full `2^n` complex state-vector simulation (configurable number of qubits, 1–20) with no quantum frameworks (no Qiskit, Cirq, etc.).
  - Built-in gates: `H` (Hadamard), `X`, `Y`, `Z`, `S`, `T`, `I` (Identity), `CNOT` (Controlled-NOT), and parameterized phase shift `R(<theta>)` (e.g. `R(PI/4)`, `R(PI)`).
- **Interactive Runner (`src/main.py`)**:
  - Line-by-line interactive prompt, Tkinter multi-line editor window, and file runner.

## Project Structure

- [src/main.py](src/main.py) — CLI menu, Tkinter program editor, and file runner
- [src/assembler.py](src/assembler.py) — Instruction parser, syntax validator, and dispatcher
- [src/control.py](src/control.py) — Quantum registers, built-in gates, slicing, and `IF`/`ELSE` control flow
- [src/operation.py](src/operation.py) — `CONCAT`, `TENSOR`, `INVERSE`, and `R(theta)` matrix builder
- [src/state.py](src/state.py) — `APPLY` tensor contraction, `MEASURE` Born-rule sampling & collapse, state formatting
- [docs.md](docs.md) — Full language specification, emulator architecture, and worked examples
- [test_cases.txt](test_cases.txt) — Sample quantum circuits and validation test cases with expected outputs
- [Input-output sample.txt](Input-output%20sample.txt) — Quick sample program and output

## How to Run

Install NumPy (the only external dependency):

```bash
pip install numpy
```

Run from the `src` directory:

```bash
cd src
python main.py
```

See [docs.md](docs.md) for full syntax documentation and execution examples.
