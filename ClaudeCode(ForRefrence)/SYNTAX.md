# QYTHOR assembly language

Case-insensitive. One instruction per line. `#` or `;` starts a comment.
Qubits are numbered from 0, left to right (`|q0 q1 q2>`).

## Instructions

| Instruction | Meaning |
|---|---|
| `INITIALIZE R n` | New register `R` of `n` qubits in `\|00..0>` (`INITIALIZER` also accepted) |
| `INITIALIZE R [0110]` | New register with the given starting bits |
| `SELECT S R start count` | `S` is a view of `count` qubits of `R` beginning at index `start`. Gates and measurements on `S` act on those qubits of `R` |
| `U TENSOR A B [C ...]` | `U = A ⊗ B ⊗ ...` (parallel; A acts on the leftmost qubits) |
| `U CONCAT A B [C ...]` | Series: apply A first, then B, ... so `U = ... B·A`. All same size |
| `U INVERSE A` | `U = A†` (conjugate transpose) |
| `U CONTROL A` | Controlled-A: one extra control qubit placed first |
| `APPLY U R` | `R = U·R`. Operator size must equal the qubit count of `R` |
| `MEASURE R RES` | Samples `R` by probabilities \|amplitude\|², collapses it, stores the bits in `RES` |
| `SHOW R` | Print a register state, or a measurement result |
| `IF RES == [10] THEN <instr> [ELSE <instr>]` | Branch on a stored result. Branches may only be `APPLY` or `SHOW` |

`APPLY` and `SHOW` print the register's state; `MEASURE` prints `Res = bits`.

## Predefined operators

`I`, `H`, `X`, `Y`, `Z` (1 qubit); `CNOT`, `CZ`, `SWAP` (2 qubits);
`R(theta)` phase shift `[[1,0],[0,e^(i·theta)]]`, written with no spaces,
e.g. `R(PI/4)`, `R(1.57)`. These names are reserved.

## Validation errors detected

unknown instruction, wrong operand count, bad names, reserved names, undefined
or wrong-kind names, invalid qubit indices in `SELECT`, operator/register size
mismatch in `APPLY`, mixed sizes in `CONCAT`, bad `IF` bit width, bad phase
expression, oversized registers (max 20 qubits) or operators (max 10).

## Running

```
python qythor.py examples/bell.qy --seed 1   # run (seed makes measurements repeatable)
python qythor.py examples/errors.qy --check  # validate only
python qythor.py                              # interactive prompt
python test_qythor.py                         # tests
```
