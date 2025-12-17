import tkinter as tk

def add(x, y):
    return x + y

def subtract(x, y):
    return x - y

def multiply(x, y):
    return x * y

def divide(x, y):
    if y == 0:
        return "Error! Division by zero."
    else:
        return x / y

def on_click(number):
    current = entry.get()
    entry.delete(0, tk.END)
    entry.insert(tk.END, str(current) + str(number))

def on_clear():
    entry.delete(0, tk.END)

def on_equal():
    expression = entry.get()
    try:
        result = eval(expression)
        entry.delete(0, tk.END)
        entry.insert(tk.END, str(result))
    except Exception as e:
        entry.delete(0, tk.END)
        entry.insert(tk.END, "Error")

# Create the main window
root = tk.Tk()
root.title("Python Calculator")
root.geometry("400x500")
root.resizable(False, False)

# Entry widget to display numbers and results
entry = tk.Entry(root, width=35, borderwidth=5)
entry.grid(row=0, column=0, columnspan=4, padx=10, pady=10)

# Button definitions for the calculator
buttons = [
    ('7', 1), ('8', 1), ('9', 1), ('/', 1),
    ('4', 2), ('5', 2), ('6', 2), ('*', 2),
    ('1', 3), ('2', 3), ('3', 3), ('-', 3),
    ('0', 4), ('+', 4), ('=', 4), ('C', 4)
]

for (text, row) in buttons:
    if text == '=':
        tk.Button(root, text=text, padx=40, pady=20, command=on_equal).grid(row=row, column=3)
    elif text == 'C':
        tk.Button(root, text=text, padx=91, pady=20, command=on_clear).grid(row=row, column=1, columnspan=2)
    else:
        tk.Button(root, text=text, padx=40, pady=20, command=lambda t=text: on_click(t)).grid(row=row, column=buttons.index((text, row)) % 4)

# Run the application
root.mainloop()