import control
import operation
import state

MAX_QUBITS = 20


def _validate_name(name, kind):
    if not name.isidentifier():
        raise ValueError(f"Invalid {kind} name: {name}")
    if kind == "register" and name in control.PREDEFINED_OPERATORS:
        raise ValueError(f"Name '{name}' is a predefined operator. Use a different name.")


def _parse_bits(token, who):
    if not (token.startswith("[") and token.endswith("]")):
        raise ValueError(f"{who}: bits must be enclosed in brackets []")
    bits = token[1:-1]
    if not bits or any(c not in ("0", "1") for c in bits):
        raise ValueError(f"{who}: bits must be a non-empty string of 0s and 1s, got {token}")
    return bits


def run_line(line):
    tokens = line.split()
    if not tokens or tokens[0].startswith("#"):
        return

    cmd = tokens[0].lower()
    if cmd == "help":
        print("Available instructions:")
        print("  INITIALIZE <register> [<size>] [<bits>]")
        print("  SELECT <subregister> <register> <start> <length>")
        print("  APPLY <operator> <register>")
        print("  <result> CONCAT <operator1> <operator2>")
        print("  <result> TENSOR <operator1> <operator2>")
        print("  <result> INVERSE <operator>")
        print("  MEASURE <register> <result>")
        print("  IF <condition> THEN <instruction> [ELSE <instruction>]")
        return

    if cmd == "initialize":
        if len(tokens) < 2:
            raise ValueError("Too few arguments for INITIALIZE. Expected: register, [size], [bits].")
        if len(tokens) > 4:
            raise ValueError("Too many arguments for INITIALIZE. Expected: register, [size], [bits].")
        result = tokens[1]
        _validate_name(result, "register")
        if len(tokens) == 2:
            size, bits = 8, None
        elif len(tokens) == 3 and tokens[2].startswith("["):
            bits = _parse_bits(tokens[2], "INITIALIZE")
            size = len(bits)
            if size > MAX_QUBITS:
                raise ValueError(f"INITIALIZE: size {size} too large. Maximum allowed size is {MAX_QUBITS}.")
        elif len(tokens) == 3 and tokens[2].isdigit():
            size = int(tokens[2])
            if size < 1 or size > MAX_QUBITS:
                raise ValueError(f"INITIALIZE: size must be between 1 and {MAX_QUBITS}.")
            bits = None
        elif len(tokens) == 4:
            if not tokens[2].isdigit():
                raise ValueError("INITIALIZE: size must be a positive integer.")
            size = int(tokens[2])
            if size < 1 or size > MAX_QUBITS:
                raise ValueError(f"INITIALIZE: size must be between 1 and {MAX_QUBITS}.")
            bits = _parse_bits(tokens[3], "INITIALIZE")
            if len(bits) != size:
                raise ValueError(f"INITIALIZE: bits length {len(bits)} does not match specified size {size}.")
        else:
            raise ValueError(f"INITIALIZE: invalid operand '{tokens[2]}'. Expected integer size or [bits].")
        control.INITIALIZE(result, size, bits)

    elif cmd == "select":
        if len(tokens) != 5:
            raise ValueError("SELECT requires exactly 4 arguments: subregister, register, start, length.")
        result, matrix = tokens[1], tokens[2]
        _validate_name(result, "register")
        control.SELECT(result, matrix, tokens[3], tokens[4])

    elif cmd == "measure":
        if len(tokens) != 3:
            raise ValueError("MEASURE requires exactly 2 arguments: register, result.")
        matrix, result = tokens[1], tokens[2]
        _validate_name(result, "result")
        state.Measure(matrix, result)

    elif cmd == "apply":
        if len(tokens) != 3:
            raise ValueError("APPLY requires exactly 2 arguments: operator, register.")
        state.Apply(tokens[1], tokens[2])

    elif len(tokens) > 1 and tokens[1].lower() == "concat":
        if len(tokens) != 4:
            raise ValueError("CONCAT requires exactly 3 operands: <result> CONCAT <operator1> <operator2>.")
        _validate_name(tokens[0], "operator")
        operation.Concat(tokens[0], tokens[2], tokens[3])

    elif len(tokens) > 1 and tokens[1].lower() == "tensor":
        if len(tokens) != 4:
            raise ValueError("TENSOR requires exactly 3 operands: <result> TENSOR <operator1> <operator2>.")
        _validate_name(tokens[0], "operator")
        operation.Tensor(tokens[0], tokens[2], tokens[3])

    elif len(tokens) > 1 and tokens[1].lower() == "inverse":
        if len(tokens) != 3:
            raise ValueError("INVERSE requires exactly 2 operands: <result> INVERSE <operator>.")
        _validate_name(tokens[0], "operator")
        operation.Inverse(tokens[0], tokens[2])

    elif cmd == "if":
        control.parse_if(line, run_line)

    else:
        raise ValueError(f"Unknown instruction: {tokens[0]}, type 'help' for a list of instructions.")


def run_program(lines):
    for i in lines:
        run_line(i)