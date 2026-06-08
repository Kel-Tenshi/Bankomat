# main.py
import tkinter as tk
from src.gui_app import ATMGuiApp

def main():
    root = tk.Tk()
    app = ATMGuiApp(root)
    root.mainloop()

if __name__ == "__main__":
    main()