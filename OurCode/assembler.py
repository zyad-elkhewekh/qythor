import control
import operation
import state

def run_line(line):
    print(f"Running line: {line}")

def run_program(lines):
    for i in lines:
        run_line(i)