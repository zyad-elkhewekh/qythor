# Qythor

A quantum computer emulator and a small assembly language for it, written in Python with NumPy only.

# Requirements
 
- Python 3 (developed and tested on 3.14)
- NumPy: `pip install numpy`. This is the only third-party package. No quantum computing library (Qiskit, Cirq, etc.) is used, every gate and operation is implemented from scratch.
- Tkinter, for the "write a whole program in a window" and file-picker options. It ships with Python on Windows and macOS. On Linux install it separately, e.g. `sudo apt install python3-tk` (Debian/Ubuntu) or `sudo dnf install python3-tkinter` (Fedora). Without it, the line-by-line mode and the typed file path still work, but `main.py` itself imports Tkinter, so it will not start.
 
Run it from the `src` folder:
 
```
python main.py
```
 
# Assembler

## Supported instructions:

- INITIALIZE `<register> [<size>] [<qubits>]`

- SELECT `<subRegister> <register> <start_index> <length>`

- APPLY `<unitary_operator_matrix> <register>`

- `<result_operator>` CONCAT `<matrix1> <matrix2>`

- `<result_operator>` TENSOR `<matrix1> <matrix2>`

- `<result_operator>` INVERSE `<matrix>`

- MEASURE `<register> <result>`

- `IF <result> == [<bits>] THEN <instruction> ELSE <instruction>`

## Syntax

General rules:

- Instruction keywords are not case sensitive (`apply` = `APPLY`). Register and operator names are (`r` and `R` are different).
- Qubit indices start at 0 and count from the left: in `|10>` qubit 0 is `1` and qubit 1 is `0`.
- Registers and operators live in separate dictionaries. A register cannot be named like a predefined operator (`H`, `CNOT`, `I`, `T`, `S`, `Z`, `Y`, `X`).
- A register holds at most 20 qubits.
- Output notation: `|R> = ...` prints the state of register `R`, `Res = 10` prints a measurement result.

---

- INITIALIZE `<char> <int>`*optional,default=8* `[<string_of_0_1>]`*optional,default=np.zeros*

  Creates register `<char>` in the basis state given by the bits, or in `|0...0>`. If only the bits are given, the size is their length. If both are given they must match. Initializing an existing name replaces that register.

<details>
<summary>example_usage</summary>

```
INITIALIZE R
INITIALIZE A 2
INITIALIZE B [1101]
INITIALIZE C 4 [1101]
```

</details>

- SELECT `<char> <char>`*in-memory* `<int> <int>`

  Creates a sub-register that is a *view* of `length` qubits of the source register, starting at index `start`. It shares the source's state, so applying a gate to it changes the source. Slicing a slice works and the start index is relative to the slice.

<details>
<summary>example_usage</summary>

```
INITIALIZE R
SELECT S R 2 5
```

`S` is qubits 2 to 6 of `R`.

</details>

- APPLY `<char> <char>`*in-memory*

  Multiplies the register by the operator. For a k-qubit register (or slice) the operator must be a unitary 2^k x 2^k matrix, otherwise an error is raised.

<details>
<summary>example_usage</summary>

```
INITIALIZE R 1
APPLY X R
```

</details>

- `<char>` CONCAT `<char>`*in-memory* `<char>`*in-memory*

  Sequential product, result = matrix1 x matrix2. The second matrix acts on the state first, as in `A * B * state`. Both must have the same size.

<details>
<summary>example_usage</summary>

```
U CONCAT H X
```

</details>

- `<char>` TENSOR `<char>`*in-memory* `<char>`*in-memory*

  Parallel product (Kronecker product), result = matrix1 ⊗ matrix2. The first matrix acts on the left qubits and the second on the right qubits. Use `I` to leave a qubit untouched.

<details>
<summary>example_usage</summary>

```
U TENSOR H I
```

</details>

- `<char>` INVERSE `<char>`*in-memory*

  Conjugate transpose (dagger) of a unitary matrix. It undoes the matrix.

<details>
<summary>example_usage</summary>

```
V INVERSE T
```

</details>

- MEASURE `<char>`*in-memory* `<char>`

  Measures the register or slice. The outcome is random with the probabilities given by the squared amplitudes, the measured qubits collapse to that outcome, and the bits are stored under the result name. Qubits that were not measured keep their remaining state.

<details>
<summary>example_usage</summary>

```
INITIALIZE R [10]
MEASURE R RES
```

</details>

- `IF <char>`*in-memory* `==` `<[string_of_qubits]> THEN INSTRUCTION<params> ELSE INSTRUCTION<params>`

  Runs the instruction after `THEN` if the stored measurement result matches the bits, otherwise the one after `ELSE` (if there is one). `!=` is also accepted. The bits must be in brackets and have the same length as the measured result, the result must have been measured earlier, and each branch is a single instruction.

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

## Classes:

- QState(self, n, basis_index=0): owns the one full state vector (length 2^n).
    - self.n = number of qubits
    - self.vec = np.zeros(2 ** n, dtype=complex) vector of qubit states
    - self.vec[basis_index] = 1

## Constants:

- `operators {}` *python dictionary*: constant unitary operator matrices. Operators created with CONCAT, TENSOR and INVERSE are added here too.

### Hadamard -> put qubit in superposition
- H: `np.array([[1, 1], [1, -1]], dtype=complex) / np.sqrt(2)`

<details>
<summary>corresponding_matrix</summary>

```
1/√2  1/√2
1/√2 -1/√2
```

</details>

### Controlled not gate -> entangle qubits
- CNOT: `np.array([[1,0,0,0],[0,1,0,0],[0,0,0,1],[0,0,1,0]], dtype=complex)`

<details>
<summary>corresponding_matrix</summary>

```
1 0 0 0
0 1 0 0
0 0 0 1
0 0 1 0
```

</details>

### Identity matrix -> Tensor product when nothing connected parallel to an operator
- I: `np.eye(2, dtype=complex)`

<details>
<summary>corresponding_matrix</summary>

```
1 0
0 1
```

</details>

### Phase shift 45 degrees
- T: `np.array([[1, 0], [0, np.exp(1j * np.pi / 4)]], dtype=complex)`

<details>
<summary>corresponding_matrix</summary>

```
1 0
0 e^(iπ/4)
```

</details>

### Phase shift 90 degrees
- S: `np.array([[1, 0], [0, np.exp(1j * np.pi / 2)]], dtype=complex)`

<details>
<summary>corresponding_matrix</summary>

e^(iπ/2) = i

```
1 0
0 i
```

</details>

### Phase shift 180 degrees
- Z: `np.array([[1, 0], [0, -1]], dtype=complex)`

<details>
<summary>corresponding_matrix</summary>

e^(iπ) = -1

```
1  0
0 -1
```

</details>

### Y gate
- Y: `np.array([[0, -1j], [1j, 0]], dtype=complex)`

<details>
<summary>corresponding_matrix</summary>

```
0 -i
i  0
```

</details>

### Not gate (classical)
- X: `np.array([[0, 1], [1, 0]], dtype=complex)`

<details>
<summary>corresponding_matrix</summary>

```
0 1
1 0
```

</details>

- `variables {}` *python dictionary*: the registers created by INITIALIZE and SELECT. Each one is `{"state": vector, "qubits": [indices], "bits": "debug string"}`. A slice shares the same `state` array as its source and only stores its own `qubits`.

- `results {}` *python dictionary*: measurement results by name, as bit strings, e.g. `results["RES"] = "10"`. Read by `IF`.

## Functions

The assembler (`assembler.py`) reads each line and calls the emulator functions below. The emulator is split over three files.

### control.py: registers and control flow

| Function | What it does |
|---|---|
| `INITIALIZE(var, capacity, vals)` | Builds a 2^n state vector with a 1 at the index given by the bits and stores the register under `var`. |
| `SELECT(var, source, n, m)` | Creates a view of `m` qubits starting at `n`, sharing the source's state. Raises an error if the slice is outside the register. |
| `parse_if(line, run)` | Splits `IF ... THEN ... ELSE ...` into condition and bodies and passes the chosen body to `run` (the assembler's `run_line`). |
| `evaluate(cond)` | Evaluates `RES == [bits]` or `RES != [bits]` against `results`. Fails if the result was never measured or has a different length. |
| `CONDITIONAL(condition, ifBody, elseBody, run)` | Runs `ifBody` if the condition is true, else `elseBody` (if any). |
| `_get(name, who)` / `_get_op(name, who)` | Look up a register / an operator by name, with a clear error if it does not exist. |

### operation.py: building operators

| Function | What it does |
|---|---|
| `Concat(result, m1, m2)` | Stores `m1 @ m2` as a new operator. |
| `Tensor(result, m1, m2)` | Stores the Kronecker product `m1 ⊗ m2`. |
| `Inverse(result, m)` | Stores the conjugate transpose. Refuses non-square or non-unitary matrices. |
| `get_matrix(name)` | Returns a stored operator as a complex NumPy matrix. |

### state.py: acting on the state

| Function | What it does |
|---|---|
| `Apply(op, reg)` | Checks that the operator is unitary and 2^k x 2^k for a k-qubit register, then multiplies it into the selected qubits of the shared state vector in place. |
| `Measure(reg, result)` | Computes the probability of each outcome from the squared amplitudes, samples one at random, zeroes the other amplitudes of the measured qubits, renormalizes, and stores the bits in `results`. |
| `format_state(psi)` / `fmt_amp(amp)` | Print a state vector as a sum of amplitudes times basis states, skipping zero amplitudes. |

### assembler.py and main.py

| Function | What it does |
|---|---|
| `run_line(line)` | Parses one instruction, checks its arguments and calls the matching function above. |
| `run_program(lines)` | Runs a list of lines in order. |
| `main()` | Menu: type instructions line by line, write a whole program in a window, or run a program file. |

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

### 7. Errors the assembler catches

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
ValueError: RES has 2 bit(s), compared to [1]
```

To apply a 1-qubit gate to a 2-qubit register, either `SELECT` the qubit first (examples 2, 3 and 6) or build a 4x4 operator with `TENSOR` (example 1).