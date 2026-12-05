# Qythor

A quantum computer assembler and emulator based on Chapter 7 of *Quantum Computing for Computer Scientists*, written from scratch in Python with NumPy only.

# Requirements

- Python 3 (developed and tested on 3.14)
- NumPy: `pip install numpy`. This is the only third-party package. No quantum computing library (Qiskit, Cirq, etc.) is used; every gate and operation is implemented from scratch.
- Tkinter, for the "write a whole program in a window" and file-picker options. It ships with Python on Windows and macOS. On Linux install it separately, e.g. `sudo apt install python3-tk` (Debian/Ubuntu) or `sudo dnf install python3-tkinter` (Fedora). Without it, the line-by-line mode and typed file path still work, though `main.py` imports `tkinter` at startup.

Run from the `src` folder:

```
python main.py
```

# Assembler

## Supported instructions

- `INITIALIZE <register> [<size>] [<bits>]`
- `SELECT <subregister> <register> <start> <length>`
- `APPLY <operator> <register>`
- `<result> CONCAT <operator1> <operator2>`
- `<result> TENSOR <operator1> <operator2>`
- `<result> INVERSE <operator>`
- `MEASURE <register> <result>`
- `IF <result> == [<bits>] THEN <instruction> [ELSE <instruction>]` (`!=` is also supported)
- `HELP` (prints the supported instructions)

## Syntax

General rules:

- Instruction keywords are not case-sensitive (`apply` = `APPLY`). Register, result, and operator names are case-sensitive (`r` and `R` are different) and must be valid identifiers (letters, digits, underscores, not starting with a digit).
- Lines starting with `#` and blank lines are ignored as comments.
- Qubit indices start at `0` and count from the left: in `|10>`, qubit `0` is `1` and qubit `1` is `0`.
- Registers and operators live in separate dictionaries. A register cannot be named after a predefined operator (`H`, `CNOT`, `I`, `T`, `S`, `Z`, `Y`, `X`), and predefined operators cannot be overwritten.
- Parameterized phase-shift gates `R(<theta>)` (for example `R(PI)`, `R(PI/4)`, `R(1.57)`) can be passed directly anywhere an operator is expected.
- A register holds between `1` and `20` qubits.
- Output notation: `|R> = ...` prints the state of register `R`, and `Res = 10` prints a measurement result.

---

- `INITIALIZE <register> [<size>] [<bits>]`

  Creates `<register>` in the basis state given by `<bits>`, or in `|0...0>` if `<bits>` is omitted.
  - If both `<size>` and `<bits>` are omitted, `<size>` defaults to `8`.
  - If only `<bits>` is given, `<size>` is `len(bits)`.
  - If both are given, they must match.
  - `<size>` must be between `1` and `20`, and `<bits>` must be a non-empty string of `0`s and `1`s in brackets.
  - Initializing an existing register name replaces that register.

<details>
<summary>example_usage</summary>

```
INITIALIZE R
INITIALIZE A 2
INITIALIZE B [1101]
INITIALIZE C 4 [1101]
```

</details>

- `SELECT <subregister> <register> <start> <length>`

  Creates a sub-register that is a *view* of `<length>` qubits of `<register>`, starting at zero-based index `<start>`. It shares the source register's state vector, so applying a gate to or measuring the sub-register updates the source register. Slicing a slice is supported, with `<start>` relative to the slice.

<details>
<summary>example_usage</summary>

```
INITIALIZE R
SELECT Q R 2 5
```

`Q` selects qubits 2 through 6 of `R`.

</details>

- `APPLY <operator> <register>`

  Applies the unitary matrix `<operator>` to `<register>` (or sub-register). For a `k`-qubit register or slice, the operator must be a unitary `2^k x 2^k` matrix; otherwise a `ValueError` is raised.

<details>
<summary>example_usage</summary>

```
INITIALIZE R 1
APPLY X R
APPLY R(PI/4) R
```

</details>

- `<result> CONCAT <operator1> <operator2>`

  Sequential composition: `<result> = operator1 * operator2`. Because the operator multiplies the state vector from the left (`operator1 * operator2 * state`), `operator2` acts on the state first, followed by `operator1`. Both matrices must have compatible inner dimensions.

<details>
<summary>example_usage</summary>

```
U CONCAT H X
```

</details>

- `<result> TENSOR <operator1> <operator2>`

  Parallel composition (Kronecker product): `<result> = operator1 ⊗ operator2`. `operator1` acts on the left qubits and `operator2` acts on the right qubits. Use `I` to leave a qubit untouched.

<details>
<summary>example_usage</summary>

```
U TENSOR H I
```

</details>

- `<result> INVERSE <operator>`

  Conjugate transpose (dagger / adjoint) of a square unitary matrix (`U† = U^-1`), which undoes `<operator>`. Rejects non-square or non-unitary matrices.

<details>
<summary>example_usage</summary>

```
V INVERSE T
```

</details>

- `MEASURE <register> <result>`

  Measures `<register>` or a sub-register. Outcomes are sampled randomly according to Born's rule (`|amplitude|^2`), the measured qubits collapse to the sampled outcome, the remaining state is renormalized, and the resulting bit string is stored under `<result>`. Qubits outside a measured slice preserve their relative state.

<details>
<summary>example_usage</summary>

```
INITIALIZE R [10]
MEASURE R RES
```

</details>

- `IF <result> == [<bits>] THEN <instruction> [ELSE <instruction>]`

  Executes `<instruction>` after `THEN` if the stored measurement `<result>` equals `<bits>`, or the optional instruction after `ELSE` otherwise. `!=` is also supported, and optional parentheses around the condition are accepted. `<bits>` must be enclosed in brackets and have the same bit width as the stored measurement `<result>`. Each branch is a single instruction.

<details>
<summary>example_usage</summary>

```
INITIALIZE R [10]
SELECT Q R 1 1
MEASURE R RES
IF RES == [10] THEN APPLY X Q ELSE APPLY I Q
```

</details>

# Emulator

## State & Storage

- `operators {}` *python dictionary*: predefined unitary operator matrices. Operators created with `CONCAT`, `TENSOR`, and `INVERSE` are stored here. Parameterized `R(<theta>)` gates are generated on demand.
- `PREDEFINED_OPERATORS`: immutable set of built-in gate names (`H`, `CNOT`, `I`, `T`, `S`, `Z`, `Y`, `X`).
- `variables {}` *python dictionary*: registers created by `INITIALIZE` and `SELECT`. Each entry is `{"state": np.ndarray, "qubits": list[int], "bits": str}`. A slice shares the same `state` array as its source and tracks its own `qubits` indices.
- `results {}` *python dictionary*: classical bit strings from `MEASURE`, e.g. `results["RES"] = "10"`. Read by `IF`.

## Built-in Gates

### Hadamard -> put qubit in superposition
- `H`: `np.array([[1, 1], [1, -1]], dtype=complex) / np.sqrt(2)`

<details>
<summary>corresponding_matrix</summary>

```
1/√2  1/√2
1/√2 -1/√2
```

</details>

### Phase shift R(theta) -> rotate phase of |1> by angle theta
- `R(theta)`: `np.array([[1, 0], [0, np.exp(1j * theta)]], dtype=complex)` (supports numbers, `+ - * /`, and `PI`, e.g. `R(PI/4)`, `R(PI)`)

<details>
<summary>corresponding_matrix</summary>

```
1  0
0  e^(i*theta)
```

</details>

### Controlled-NOT -> entangle qubits
- `CNOT`: `np.array([[1,0,0,0],[0,1,0,0],[0,0,0,1],[0,0,1,0]], dtype=complex)`

<details>
<summary>corresponding_matrix</summary>

```
1 0 0 0
0 1 0 0
0 0 0 1
0 0 1 0
```

</details>

### Identity -> leave specified qubits untouched
- `I`: `np.eye(2, dtype=complex)`

<details>
<summary>corresponding_matrix</summary>

```
1 0
0 1
```

</details>

### Phase shift 45 degrees (pi/4)
- `T`: `np.array([[1, 0], [0, np.exp(1j * np.pi / 4)]], dtype=complex)`

<details>
<summary>corresponding_matrix</summary>

```
1 0
0 e^(iπ/4)
```

</details>

### Phase shift 90 degrees (pi/2)
- `S`: `np.array([[1, 0], [0, np.exp(1j * np.pi / 2)]], dtype=complex)`

<details>
<summary>corresponding_matrix</summary>

e^(iπ/2) = i

```
1 0
0 i
```

</details>

### Phase shift 180 degrees (pi)
- `Z`: `np.array([[1, 0], [0, -1]], dtype=complex)`

<details>
<summary>corresponding_matrix</summary>

e^(iπ) = -1

```
1  0
0 -1
```

</details>

### Pauli-Y gate
- `Y`: `np.array([[0, -1j], [1j, 0]], dtype=complex)`

<details>
<summary>corresponding_matrix</summary>

```
0 -i
i  0
```

</details>

### Pauli-X (NOT) gate
- `X`: `np.array([[0, 1], [1, 0]], dtype=complex)`

<details>
<summary>corresponding_matrix</summary>

```
0 1
1 0
```

</details>

## Architecture & Functions

The assembler (`assembler.py`) parses and validates each line, then calls the emulator modules below.

### control.py: registers and control flow

| Function | What it does |
|---|---|
| `INITIALIZE(var, capacity, vals)` | Builds a `2^n` complex state vector with `1` at the basis index given by the bits and stores the register under `var`. |
| `SELECT(var, source, n, m)` | Creates a view of `m` qubits starting at `n`, sharing the source's state. Raises `ValueError` if indices are invalid or out of range. |
| `parse_if(line, run)` | Parses `IF ... THEN ... [ELSE ...]` and executes the matching branch via `run`. |
| `evaluate(cond)` | Evaluates `RES == [bits]` or `RES != [bits]` against `results`. Fails if the result was never measured or has a mismatched bit length. |
| `CONDITIONAL(condition, ifBody, elseBody, run)` | Runs `ifBody` if `condition` is true, else `elseBody` (if provided). |
| `reset()` | Clears registers, measurement results, and user-defined operators. |
| `_get(name, who)` / `_get_op(name, who)` | Look up a register or operator by name, raising a clear `ValueError` if missing. |

### operation.py: building operators

| Function | What it does |
|---|---|
| `Concat(result, m1, m2)` | Stores `m1 @ m2` as a new operator. |
| `Tensor(result, m1, m2)` | Stores the Kronecker product `m1 ⊗ m2`. |
| `Inverse(result, m)` | Stores the conjugate transpose (`U†`). Rejects non-square or non-unitary matrices. |
| `get_matrix(name)` | Returns a stored or parameterized `R(theta)` operator as a complex NumPy matrix. |

### state.py: acting on the state

| Function | What it does |
|---|---|
| `Apply(operationMatrix, operatedOnMatrix)` | Verifies the operator is unitary and `2^k x 2^k` for a `k`-qubit register/slice, then evolves the selected qubits in place using tensor contraction. |
| `Measure(matrix, result)` | Computes marginal probabilities from squared amplitudes, samples an outcome, collapses and renormalizes the state vector, and stores the bits in `results`. |
| `format_state(psi)` / `fmt_amp(amp)` | Formats a state vector in ket notation, skipping zero amplitudes. |

### assembler.py and main.py

| Function | What it does |
|---|---|
| `run_line(line)` | Parses and validates one instruction, then dispatches it to the emulator. |
| `run_program(lines)` | Executes a sequence of instruction lines in order. |
| `main()` | Interactive menu: type instructions line by line, write a full program in a Tkinter editor window, or run a program file (catching and printing errors without crashing). |

# Examples of quantum assembly programs and their corresponding execution results

Measurements are random, so the `Res` line changes from run to run. Every other line is deterministic. Where the outcome varies, the possible values are listed.

### 1. Uniform superposition

Hadamard on both qubits gives all four basis states the same amplitude.

```
INITIALIZE R 2
U TENSOR H H
APPLY U R
MEASURE R RES
```

```
|R> = |00>
U = H ⊗ H  (4x4)
|R> = 0.5000|00>+0.5000|01>+0.5000|10>+0.5000|11>
Res = 10
```

`Res` is `00`, `01`, `10` or `11`, each with probability 25%.

### 2. Bell state (entanglement)

`SELECT` gives a handle to the first qubit only. H puts it in superposition and CNOT entangles the second qubit with it.

```
INITIALIZE R 2
SELECT Q R 0 1
APPLY H Q
APPLY CNOT R
MEASURE R RES
```

```
|R> = |00>
|Q> = |0>
|Q> applied; full state = 0.7071|00>+0.7071|10>
|R> = 0.7071|00>+0.7071|11>
Res = 11
```

`Res` is `00` or `11`, 50% each. It is never `01` or `10`, because the two qubits always agree.

### 3. Flipping one qubit

X on the first qubit of `|01>` gives `|11>`. This one has no randomness.

```
INITIALIZE R [01]
SELECT Q R 0 1
APPLY X Q
MEASURE R RES
```

```
|R> = |01>
|Q> = |0>
|Q> applied; full state = 1.0000|11>
Res = 11
```

### 4. Undoing a gate with INVERSE

Applying H and then its inverse returns the register to `|0>` with probability 1.

```
INITIALIZE R 1
APPLY H R
HI INVERSE H
APPLY HI R
MEASURE R RES
```

```
|R> = |0>
|R> = 0.7071|0>+0.7071|1>
HI = inverse(H)
|R> = 1.0000|0>
Res = 0
```

### 5. Building a gate with CONCAT

H, then Z, then H is the same as X, so applying it to `|0>` gives `|1>`.

```
INITIALIZE R 1
A CONCAT Z H
B CONCAT H A
APPLY B R
MEASURE R RES
```

```
|R> = |0>
A = Z * H  (2x2)
[[ 0.7071+0.j  0.7071+0.j]
 [-0.7071+0.j  0.7071+0.j]]
B = H * A  (2x2)
[[-0.+0.j  1.+0.j]
 [ 1.+0.j -0.+0.j]]
|R> = 1.0000|1>
Res = 1
```

### 6. Measuring a slice and branching on the result

The first qubit is measured, and the second qubit is flipped only if the first one came out as 1, so the two qubits always end up equal. A branch that does nothing is written `APPLY I`.

```
INITIALIZE R 2
SELECT A R 0 1
SELECT B R 1 1
APPLY H A
MEASURE A M
IF M == [1] THEN APPLY X B ELSE APPLY I B
MEASURE R RES
```

If the first qubit measures 0:

```
|R> = |00>
|A> = |0>
|B> = |0>
|A> applied; full state = 0.7071|00>+0.7071|10>
M = 0
|B> applied; full state = 1.0000|00>
Res = 00
```

If it measures 1:

```
|R> = |00>
|A> = |0>
|B> = |0>
|A> applied; full state = 0.7071|00>+0.7071|10>
M = 1
|B> applied; full state = 1.0000|11>
Res = 11
```

Measuring `A` collapsed the whole shared state, so the later `MEASURE R RES` always agrees with `M`.

### 7. Phase shift with `R(theta)`

`H`, then `R(PI)`, then `H` turns `|0>` into `|1>`:

```
INITIALIZE R 1
APPLY H R
APPLY R(PI) R
APPLY H R
```

```
|R> = |0>
|R> = 0.7071|0>+0.7071|1>
|R> = 0.7071|0>-0.7071|1>
|R> = 1.0000|1>
```

### 8. Errors the assembler catches

An operator whose size does not match the register is rejected before anything is changed:

```
INITIALIZE R 2
APPLY H R
```

```
|R> = |00>
ValueError: Apply: operation matrix H has shape (2, 2), expected (4, 4) for 2 qubits
```

A condition that compares different lengths is rejected too:

```
INITIALIZE R 2
MEASURE R RES
IF RES == [1] THEN APPLY CNOT R
```

```
|R> = |00>
Res = 00
ValueError: RES has 2 bit(s), compared to [1]
```

Invalid qubit indices in `SELECT` or invalid instructions/operands are also caught cleanly:

```
INITIALIZE R 2
SELECT Q R 1 2
```

```
|R> = |00>
ValueError: SELECT: slice [1, 3) is outside a 2-qubit register
```

To apply a 1-qubit gate to a 2-qubit register, either `SELECT` the qubit first (examples 2, 3 and 6) or build a 4x4 operator with `TENSOR` (example 1).