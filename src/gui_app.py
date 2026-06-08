# src/gui_app.py
import tkinter as tk
from tkinter import messagebox
from src.atm_core import ATMCore, ATMError

class ATMGuiApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Банкомат Терминал")
        self.root.geometry("450x400")
        self.root.resizable(False, False)
        
        # Инициализируем ядро бизнес-логики
        self.atm = ATMCore()
        
        # Контейнер для экранов
        self.current_frame = None
        
        # Запускаем начальный экран приветствия и авторизации
        self.show_auth_screen()

    def clear_frame(self):
        """Очищает текущий экран перед отрисовкой нового."""
        if self.current_frame:
            self.current_frame.destroy()
        self.current_frame = tk.Frame(self.root, padx=20, pady=20)
        self.current_frame.pack(fill=tk.BOTH, expand=True)

    def show_auth_screen(self):
        """Экран авторизации (ФТ-1, ФТ-2, НФТ-5)."""
        self.clear_frame()
        
        tk.Label(self.current_frame, text="ДОБРО ПОЖАЛОВАТЬ", font=("Arial", 16, "bold")).pack(pady=10)
        tk.Label(self.current_frame, text="Вставьте карту (Введите номер карты):", font=("Arial", 10)).pack(pady=5)
        
        card_entry = tk.Entry(self.current_frame, font=("Arial", 12), justify="center")
        card_entry.pack(pady=5)
        card_entry.insert(0, "1111-2222")  # Подсказка для быстрой проверки
        
        tk.Label(self.current_frame, text="Введите ПИН-код:", font=("Arial", 10)).pack(pady=5)
        
        # show="*" выполняет требование НФТ-5 (маскирование ввода)
        pin_entry = tk.Entry(self.current_frame, font=("Arial", 12), show="*", justify="center")
        pin_entry.pack(pady=5)
        
        def handle_login():
            card = card_entry.get().strip()
            pin = pin_entry.get().strip()
            
            # Валидация на пустые поля на уровне интерфейса
            if not card or not pin:
                messagebox.showerror("Ошибка ввода", "Поля 'Номер карты' и 'ПИН-код' не могут быть пустыми!")
                return
            
            try:
                # Проверяем существование карты в базе ДО вызова аутентификации
                account_exists = self.atm.get_account_data(card) is not None
                
                success = self.atm.authenticate(card, pin)
                if success:
                    self.show_main_menu()
                else:
                    if not account_exists:
                        # Если карты вообще нет, выводим безопасное сообщение без счетчиков
                        messagebox.showerror("Ошибка авторизации", "Учетные данные не найдены в системе.")
                    else:
                        # Если карта существует, но пин неверный — показываем реальный остаток попыток
                        acc = self.atm.get_account_data(card)
                        attempts_left = 3 - acc["attempts"]
                        messagebox.showerror("Ошибка", f"Неверный ПИН-код.\nОсталось попыток: {attempts_left}")
            except ATMError as e:
                messagebox.showerror("Блокировка", str(e))

        tk.Button(self.current_frame, text="Войти", font=("Arial", 12, "bold"), bg="#4CAF50", fg="white", 
                  command=handle_login, width=15, height=1).pack(pady=20)

    def show_main_menu(self):
        """Главное меню банкомата."""
        self.clear_frame()
        
        card_num = self.atm.current_card
        tk.Label(self.current_frame, text=f"Карта: {card_num}", font=("Arial", 10, "italic"), fg="gray").pack(anchor="w")
        tk.Label(self.current_frame, text="ГЛАВНОЕ МЕНЮ", font=("Arial", 14, "bold")).pack(pady=10)
        
        buttons_frame = tk.Frame(self.current_frame)
        buttons_frame.pack(pady=10)
        
        # Кнопки меню
        tk.Button(buttons_frame, text="Проверить баланс", width=20, command=self.handle_balance).grid(row=0, column=0, padx=10, pady=5)
        tk.Button(buttons_frame, text="Пополнить счет", width=20, command=lambda: self.show_input_screen("Пополнение счета", self.handle_deposit)).grid(row=0, column=1, padx=10, pady=5)
        tk.Button(buttons_frame, text="Снять наличные", width=20, command=lambda: self.show_input_screen("Снятие наличных", self.handle_withdraw)).grid(row=1, column=0, padx=10, pady=5)
        tk.Button(buttons_frame, text="История операций", width=20, command=self.handle_history).grid(row=1, column=1, padx=10, pady=5)
        tk.Button(buttons_frame, text="Сменить ПИН-код", width=20, command=self.show_change_pin_screen).grid(row=2, column=0, padx=10, pady=5)
        
        # Кнопка выхода (ФТ-10)
        def handle_logout():
            self.atm.logout()
            self.show_auth_screen()
            messagebox.showinfo("Сессия завершена", "Карта успешно извлечена. Всего доброго!")

        tk.Button(self.current_frame, text="Завершить работу", bg="#f44336", fg="white", font=("Arial", 10, "bold"),
                  command=handle_logout, width=20).pack(pady=20)

    def handle_balance(self):
        """ФТ-3: Вывод баланса."""
        balance = self.atm.check_balance()
        messagebox.showinfo("Баланс счета", f"Текущий баланс вашего счета составляет:\n{balance} у.е.")

    def show_input_screen(self, title, success_callback):
        """Универсальный экран для ввода сумм (Пополнение/Снятие)."""
        self.clear_frame()
        
        tk.Label(self.current_frame, text=title, font=("Arial", 14, "bold")).pack(pady=20)
        tk.Label(self.current_frame, text="Введите сумму (целое число):", font=("Arial", 11)).pack(pady=5)
        
        amount_entry = tk.Entry(self.current_frame, font=("Arial", 12), justify="center")
        amount_entry.pack(pady=5)
        amount_entry.focus()
        
        def submit():
            raw_val = amount_entry.get().strip()
            
            # НФТ-2: Защита от букв и дробных чисел
            try:
                # Если в строке есть точка/запятая, выдаем красивую ошибку, а не системный ValueError
                if "." in raw_val or "," in raw_val:
                    messagebox.showerror("Ошибка ввода", "Сумма должна быть целым числом. Банкомат не работает с копейками!")
                    return
                amount = int(raw_val)
            except ValueError:
                messagebox.showerror("Ошибка ввода", "Некорректный ввод! Пожалуйста, используйте только цифры.")
                return
                
            success_callback(amount)

        tk.Button(self.current_frame, text="Подтвердить", bg="#4CAF50", fg="white", command=submit, width=15).pack(pady=15)
        tk.Button(self.current_frame, text="Назад в меню", command=self.show_main_menu, width=15).pack()

    def handle_deposit(self, amount):
        """Обработчик пополнения (ФТ-7)."""
        try:
            new_balance = self.atm.deposit(amount)
            messagebox.showinfo("Успех", f"Счет успешно пополнен на {amount} у.е.\nНовый баланс: {new_balance} у.е.")
            self.show_main_menu()
        except ATMError as e:
            messagebox.showerror("Ошибка транзакции", str(e))

    def handle_withdraw(self, amount):
        """Обработчик снятия наличных (ФТ-4, ФТ-5, ФТ-6)."""
        try:
            new_balance = self.atm.withdraw(amount)
            messagebox.showinfo("Успех", f"Операция одобрена. Выдано: {amount} у.е.\nОстаток на счете: {new_balance} у.е.")
            self.show_main_menu()
        except ATMError as e:
            messagebox.showerror("Ошибка транзакции", str(e))

    def handle_history(self):
        """ФТ-9: Окно истории операций."""
        history = self.atm.get_history()
        
        history_window = tk.Toplevel(self.root)
        history_window.title("История операций")
        history_window.geometry("350x250")
        
        tk.Label(history_window, text="Выписка по счету:", font=("Arial", 11, "bold")).pack(pady=5)
        
        txt_box = tk.Text(history_window, wrap=tk.WORD, width=40, height=10)
        txt_box.pack(padx=10, pady=5)
        
        if not history:
            txt_box.insert(tk.END, "История операций пуста.")
        else:
            for record in history:
                txt_box.insert(tk.END, record + "\n")
                
        txt_box.config(state=tk.DISABLED)
        tk.Button(history_window, text="Закрыть", command=history_window.destroy, width=12).pack(pady=5)

    def show_change_pin_screen(self):
        """ФТ-8: Экран изменения ПИН-кода."""
        self.clear_frame()
        
        tk.Label(self.current_frame, text="Смена ПИН-кода", font=("Arial", 14, "bold")).pack(pady=10)
        
        tk.Label(self.current_frame, text="Старый ПИН-код:").pack()
        old_pin = tk.Entry(self.current_frame, show="*", justify="center")
        old_pin.pack(pady=2)
        
        tk.Label(self.current_frame, text="Новый ПИН-код (4 цифры):").pack()
        new_pin1 = tk.Entry(self.current_frame, show="*", justify="center")
        new_pin1.pack(pady=2)
        
        tk.Label(self.current_frame, text="Повторите новый ПИН-код:").pack()
        new_pin2 = tk.Entry(self.current_frame, show="*", justify="center")
        new_pin2.pack(pady=2)
        
        def submit_pin():
            try:
                self.atm.change_pin(old_pin.get(), new_pin1.get(), new_pin2.get())
                messagebox.showinfo("Успех", "ПИН-код успешно изменен!")
                self.show_main_menu()
            except ATMError as e:
                messagebox.showerror("Ошибка", str(e))

        tk.Button(self.current_frame, text="Изменить", bg="#4CAF50", fg="white", command=submit_pin, width=15).pack(pady=10)
        tk.Button(self.current_frame, text="Отмена", command=self.show_main_menu, width=15).pack()