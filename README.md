# Hello QYTHOR!

Quantum pYTHOn emulatOR

## this repo houses:

-  a trivial quantum computing emulator written in python

- along side a simple custom assembler for created instructions

- example [here](<Input-output sample.txt>)   

> [!IMPORTANT]
> we must refer to chapter `7` of the book or lab `7`.
> it is almost a requirement to read either of them to understand what we'll be doing.

## todo list:

- [X] assembler, simple window to write instructions in:
	1. initializing/assigning operation: `INITIALIZE R n/[xxxxxxxx]` -> create list of 8 qubits with default value 0s unless defined in brackets, or define the number of qubits `n`.
	2. slicing operation: `SELECT S R n m` -> select `m` qubits from `R` register starting from the `n`th qubit and reserve in `S`.
	3. predefined matrices (may be more):
		- H -> hadamard `1/sqrt(2) * [[1,-1], [1,1]]` 
		- CNOT -> controlled not `[ [1,0,0,0],[0,1,0,0],[0,0,0,1],[0,0,1,0] ]`
		-  R(0) -> pahse shift
		-  I -> identity
	4. sequential product: `U CONCAT H CNOT` -> store in U product of multiplying H and CNOT as if they were connected in series in a circuit.
	5. parallel product: `U TENSOR H CNOT` -> store in U product of multiplying H and CNOT as if they were connected in parallel in a circuit.
	6. dagger: `U1 INVERSE U2` -> compute in U1 the inverse (dagger = adjoint = transpose+conjugate) of U2, such that U1 = U2_dagger.
	7. measurement: `MEASURE R RES` -> measure the state vector `R` and store in `RES` where the mesurment is the highest coefficient (probability) meaning the vector is most likely to be in this state.
	8. mult. state vector (register or subregister) with unitary matrix operator U: `APPLY U R` -> apply the operator U (for example can be H) on vector R, putting it in super position.
	9. control structure: `IF RES == [10] THEN APPLY CNOT R ELSE APPLY H R`.
	10. simple window (cli like) to write these instructions in to be then interpreted by the emulator.

> [!NOTE]
> FINAL DELIVERABLE / SHAPE OF USABLE PRODUCT OPEN FOR DISCUSSION

- [X] emulator (assembler instructions' logic), mainly vector/matrices operations:
	- write logic for the required instructions like we did in first 2-3 labs, applying matrix and vector multiplication while KEEPING track of values.

- [X] validator making sure it validates input either incorrect instruction syntax or impossible consecutive instructions or wrong state etc.

- [ ] [SUGGESTION] implement SHOW instruction to display matrix.

- [ ] [OPTIONAL] visually represent quantum circuits or states using plots.

- [ ] [SUGGESTION] create visual based assembler along side visual representation of circuit (drag and drop instructions, gates and circuit formation).