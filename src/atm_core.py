# src/atm_core.py
from datetime import datetime

class ATMError(Exception):
    """Базовое исключение для ошибок банкомата."""
    pass

class CardBlockedError(ATMError):
    """Исключение: Карта заблокирована."""
    pass

class InvalidAmountError(ATMError):
    """Исключение: Некорректная сумма (отрицательная, не целая, не кратная)."""
    pass

class InsufficientFundsError(ATMError):
    """Исключение: Недостаточно средств на счете."""
    pass


class ATMCore:
    def __init__(self):
        # Имитируем базу данных карт в памяти банкомата
        # Номер карты -> {pin, balance, login_attempts, is_blocked, history}
        self.accounts = {
            "1111-2222": {
                "pin": "1234",
                "balance": 10000,
                "attempts": 0,
                "is_blocked": False,
                "history": []
            },
            "5555-6666": {
                "pin": "0000",
                "balance": 500,
                "attempts": 0,
                "is_blocked": False,
                "history": []
            }
        }
        # Состояние текущей сессии
        self.current_card = None
        self.is_authorized = False

    def get_account_data(self, card_number):
        """Вспомогательный метод для получения данных карты."""
        return self.accounts.get(card_number)

    def authenticate(self, card_number, pin):
        """ФТ-1, ФТ-2, ФТ-10. Аутентификация пользователя."""
        self.logout()  # Сброс старой сессии

        account = self.get_account_data(card_number)
        if not account:
            return False  # Карта не найдена (TC-5.5)

        if account["is_blocked"]:
            raise CardBlockedError("Карта заблокирована.")

        if account["pin"] == pin:
            account["attempts"] = 0  # ФТ-2: сброс счетчика при успехе (TC-1.6)
            self.current_card = card_number
            self.is_authorized = True
            return True
        else:
            account["attempts"] += 1
            if account["attempts"] >= 3:
                account["is_blocked"] = True  # ФТ-2: блокировка (TC-1.5)
                raise CardBlockedError("Карта заблокирована из-за 3-х неверных попыток ввода ПИН-кода.")
            return False

    def check_balance(self):
        """ФТ-3. Просмотр текущего баланса."""
        if not self.is_authorized:
            raise ATMError("Требуется авторизация.")
        return self.accounts[self.current_card]["balance"]

    def deposit(self, amount):
        """ФТ-7. Внесение наличных на счет."""
        if not self.is_authorized:
            raise ATMError("Требуется авторизация.")
        
        # НФТ-2: Валидация входных данных (целое число, больше нуля)
        if not isinstance(amount, int) or amount <= 0:
            raise InvalidAmountError("Сумма пополнение должна быть целым положительным числом.")
            
        account = self.accounts[self.current_card]
        account["balance"] += amount
        
        # ФТ-9: Логирование операции
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        account["history"].append(f"[{timestamp}] Пополнение: +{amount} у.е.")
        return account["balance"]

    def withdraw(self, amount):
        """ФТ-4, ФТ-5, ФТ-6. Снятие наличных (Содержит скрытый дефект)."""
        if not self.is_authorized:
            raise ATMError("Требуется авторизация.")
            
        if not isinstance(amount, int) or amount <= 0:
            raise InvalidAmountError("Сумма снятия должна быть целым положительным числом.")
            
        if amount > 50000: #здесь
            raise InvalidAmountError("Превышен максимальный лимит снятия за одну операцию (50 000 у.е.).")
            
        if amount % 100 != 0:
            raise InvalidAmountError("Сумма должна быть кратна минимальному номиналу (100 у.е.).")
            
        account = self.accounts[self.current_card]
        
        if amount > account["balance"]:
            raise InsufficientFundsError("Недостаточно средств на счете.")
            
        account["balance"] -= amount
        
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        account["history"].append(f"[{timestamp}] Снятие: -{amount} у.е.")
        return account["balance"]

    def change_pin(self, old_pin, new_pin1, new_pin2):
        """ФТ-8. Модификация ПИН-кода."""
        if not self.is_authorized:
            raise ATMError("Требуется авторизация.")
            
        account = self.accounts[self.current_card]
        
        if account["pin"] != old_pin:
            raise ATMError("Текущий ПИН-код введен неверно.")
            
        if new_pin1 != new_pin2:
            raise ATMError("Введенные ПИН-коды не совпадают.")
            
        # НФТ-2: Проверка формата (4 цифры)
        if not (len(new_pin1) == 4 and new_pin1.isdigit()):
            raise InvalidAmountError("ПИН-код должен состоять только из 4 цифр.")
            
        account["pin"] = new_pin1
        return True

    def get_history(self):
        """ФТ-9. Получение истории операций."""
        if not self.is_authorized:
            raise ATMError("Требуется авторизация.")
        return self.accounts[self.current_card]["history"]

    def logout(self):
        """ФТ-10. Завершение сессии."""
        self.current_card = None
        self.is_authorized = False