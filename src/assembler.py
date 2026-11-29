import control
import operation
import state

def run_line(line):
    tokens = line.split()
    if (not tokens or tokens[0].startswith("#")):
        return
    elif (tokens[0].lower() == "help"):
        print("Available instructions:")
        print("  INITIALIZE <result> <size> [<bits>]")
        print("  SELECT <result> <matrix> <n> <m>")
        print("  APPLY <operationMatrix> <matrix>")
        print("  CONCAT <result> <matrix1> <matrix2>")
        print("  TENSOR <result> <matrix1> <matrix2>")
        print("  INVERSE <result> <matrix>")
        print("  MEASURE <result> <matrix>")
        print("  IF <condition> THEN <instruction> [ELSE <instruction>]")
        return
    elif (tokens[0].lower() == "initialize"):
        if (len(tokens) > 4):
            print("Too many arguments for Initialize. Expected: result, size, [bits].")
            return
        if (len(tokens) < 2):
            print("Too few arguments for Initialize. Expected at least: result.")
            return
        result = tokens[1]
        if (result in control.operators):
            print(f"Matrix {result} is a predefined operator. Use a different name.")
            return
        if (len(tokens) == 2):
            size = 8
            bits = None
        elif (len(tokens) == 3 and tokens[2][0] == '['):
            size = len(tokens[2]) - 2  # exclude brackets
            bits = tokens[2][1:-1]  # exclude brackets
        elif (len(tokens) == 3 and tokens[2].isdigit()):
            if (int(tokens[2]) > 20):
                        print("Size too large. Maximum allowed size is 20.")
                        return
            size = int(tokens[2])
            bits = None
        elif (len(tokens) == 4):
            if (not tokens[2].isdigit()):
                print("Size must be an integer.")
                return
            size = int(tokens[2])
            if (size > 20):
                print("Size too large. Maximum allowed size is 20.")
                return
            if (tokens[3][0] != '[' or tokens[3][-1] != ']'):
                print("Bits must be enclosed in brackets [].")
                return
            bits = tokens[3][1:-1]  # exclude brackets
            if (len(bits) != size):
                print(f"Bits length {len(bits)} does not match specified size {size}.")
                return
        control.INITIALIZE(result, size, bits)
    elif (tokens[0].lower() == "select"):
        if (len(tokens) != 5):
            print("Select requires exactly 4 arguments: result, matrix, n, m.")
            return
        result = tokens[1]
        matrix = tokens[2]
        n = int(tokens[3])
        m = int(tokens[4])
        control.SELECT(result, matrix, n, m)
    elif (tokens[0].lower() == "measure"):
        if (len(tokens) != 3):
            print("Measure requires exactly 2 arguments: result, matrix.")
            return
        matrix = tokens[1]
        result = tokens[2]
        state.Measure(matrix, result)
    elif (tokens[0].lower() == "apply"):
        if (len(tokens) != 3):
            print("Apply requires exactly 2 arguments: operationMatrix, Matrix Operated On.")
            return
        operationMatrix = tokens[1]
        operatedOnMatrix = tokens[2]
        state.Apply(operationMatrix, operatedOnMatrix)
    elif (len(tokens) > 1 and tokens[1].lower() == "concat"):
        if (len(tokens) != 4):
            print("Concat requires exactly 3 arguments: result, matrix1, matrix2.")
            return
        result = tokens[0]
        matrix1 = tokens[2]
        matrix2 = tokens[3]
        operation.Concat(result, matrix1, matrix2)
    elif (len(tokens) > 1 and tokens[1].lower() == "tensor"):
        if (len(tokens) != 4):
            print("Tensor requires exactly 3 arguments: result, matrix1, matrix2.")
            return
        result = tokens[0]
        matrix1 = tokens[2]
        matrix2 = tokens[3]
        operation.Tensor(result, matrix1, matrix2)
    elif (len(tokens) > 1 and tokens[1].lower() == "inverse"):
        if (len(tokens) != 3):
            print("Inverse requires exactly 2 arguments: result, matrix.")
            return
        result = tokens[0]
        matrix = tokens[2]
        operation.Inverse(result, matrix)
    elif (tokens[0].lower() == "if"):
        control.parse_if(line, run_line)
    else:
        print(f"Unknown instruction: {tokens[0]}, type 'Help' for a list of instructions.")
        return

    

def run_program(lines):
    for i in lines:
        run_line(i)