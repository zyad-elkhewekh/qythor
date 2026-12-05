import tkinter as tk

import assembler
import control


def type_code():
    print("\nType one instruction per line. Type 'back' to return to the menu.")
    while True:
        line = input(">>> ")
        if line.strip().lower() == "back":
            return
        try:
            assembler.run_line(line)
        except Exception as e:
            print(f"{type(e).__name__}: {e}")


def write_program():
    """Open a window, write the whole program in it, press Run."""
    window = tk.Tk()
    window.title("Qythor - write your program")

    box = tk.Text(window, width=60, height=20)
    box.pack(padx=10, pady=10)

    def run():
        lines = box.get("1.0", tk.END).splitlines()
        print("\nRunning program\n")
        control.reset()
        try:
            assembler.run_program(lines)
        except Exception as e:
            print(f"{type(e).__name__}: {e}")

    tk.Button(window, text="Run", command=run).pack(pady=(0, 10))
    window.mainloop()


def choose_file():
    try:
        from tkinter import filedialog
        root = tk.Tk()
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
    control.reset()
    try:
        assembler.run_program(lines)
    except Exception as e:
        print(f"{type(e).__name__}: {e}")


def main():
    while True:
        print("\n=== Qythor Compiler ===")
        print("1. Start typing code line by line")
        print("2. Write a whole program in a window and run it")
        print("3. Choose a file from the PC and run it")
        print("4. Exit")
        choice = input("Choose an option: ").strip()
        if choice == "1":
            type_code()
        elif choice == "2":
            write_program()
        elif choice == "3":
            run_file()
        elif choice == "4":
            print("Goodbye!")
            return
        else:
            print("Please enter 1, 2, 3 or 4.")


if __name__ == "__main__":
    main()