import assembler


def type_code():
    print("\nType one instruction per line. Type 'back' to return to the menu.")
    while True:
        line = input(">>> ")
        if line.strip().lower() == "back":
            return
        assembler.run_line(line)


def choose_file():
    try:
        import tkinter
        from tkinter import filedialog
        root = tkinter.Tk()
        root.withdraw()
        root.attributes("-topmost", True)
        path = filedialog.askopenfilename(
            title="Choose a program file",
            filetypes=[("Text / assembly", "*.txt *.qy *.asm"), ("All files", "*.*")])
        root.destroy()
    except Exception:
        path = input("Enter the full path of the file: ").strip().strip('"')
    return path


def run_file():
    path = choose_file()
    if not path:
        print("No file chosen.")
        return
    try:
        with open(path, encoding="utf-8") as f:
            lines = f.read().splitlines()
    except OSError as e:
        print(f"Could not open file: {e}")
        return
    print(f"\nRunning {path}\n")
    assembler.run_program(lines)

def main():
    while True:
        print("\n=== Quantum Assembler ===")
        print("1. Start typing code line by line")
        print("2. Choose a file from the PC and run it")
        print("3. Exit")
        choice = input("Choose an option: ").strip()
        if choice == "1":
            type_code()
        elif choice == "2":
            run_file()
        elif choice == "3":
            print("Goodbye!")
            return
        else:
            print("Please enter 1, 2 or 3.")


if __name__ == "__main__":
    main()
