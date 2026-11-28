import control
import operation
import state

def run_line(line):
    tokens = line.split()
    if not tokens:
        return
    if (tokens[0].lower() == "initialize"):
        if (len(tokens) < 3):
            raise ValueError("Initialize requires at least 2 arguments: result and size.")
        elif (len(tokens) > 4):
            raise ValueError("Too many arguments for Initialize. Expected: result, size, [bits].")
        result = tokens[1]
        size = int(tokens[2])
        bits = [int(b) for b in tokens[3:]] if len(tokens) > 3 else None
        control.Initialize(result, size, bits)
    elif (tokens[0].lower() == "select"):
        if (len(tokens) != 5):
            raise ValueError("Select requires exactly 4 arguments: result, matrix, n, m.")
        result = tokens[1]
        matrix = tokens[2]
        n = int(tokens[3])
        m = int(tokens[4])
        control.Select(result, matrix, n, m)
    elif (tokens[0].lower() == "measure"):
        if (len(tokens) != 3):
            raise ValueError("Measure requires exactly 2 arguments: result, matrix.")
        result = tokens[1]
        matrix = tokens[2]
        state.Measure(result, matrix)
    elif (tokens[0].lower() == "apply"):
        if (len(tokens) != 3):
            raise ValueError("Apply requires exactly 2 arguments: operationMatrix, Matrix Operated On.")
        operationMatrix = tokens[1]
        operatedOnMatrix = tokens[2]
        state.Apply(operationMatrix, operatedOnMatrix)
    elif (tokens[1].lower() == "concat"):
        if (len(tokens) != 4):
            raise ValueError("Concat requires exactly 3 arguments: result, matrix1, matrix2.")
        result = tokens[0]
        matrix1 = tokens[2]
        matrix2 = tokens[3]
        operation.Concat(result, matrix1, matrix2)
    elif (tokens[1].lower() == "tensor"):
        if (len(tokens) != 4):
            raise ValueError("Tensor requires exactly 3 arguments: result, matrix1, matrix2.")
        result = tokens[0]
        matrix1 = tokens[2]
        matrix2 = tokens[3]
        operation.Tensor(result, matrix1, matrix2)
    elif (tokens[1].lower() == "inverse"):
        if (len(tokens) != 3):
            raise ValueError("Inverse requires exactly 2 arguments: result, matrix.")
        result = tokens[0]
        matrix = tokens[2]
        operation.Inverse(result, matrix)
    

def run_program(lines):
    for i in lines:
        run_line(i)