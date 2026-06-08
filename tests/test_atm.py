# tests/test_atm.py
import unittest
from src.atm_core import ATMCore, CardBlockedError, InvalidAmountError, InsufficientFundsError, ATMError

class TestATMCore(unittest.TestCase):

    def setUp(self):
        """Метод выполняется ПЕРЕД каждым тест-кейсом. Создаем чистый объект банкомата."""
        self.atm = ATMCore()

    # =========================================================================
    # НАБОР №1: АУТЕНТИФИКАЦИЯ И БЛОКИРОВКА
    # =========================================================================

    def test_suite_1_authentication(self):
        # TC-1.1: Успешная авторизация
        self.assertTrue(self.atm.authenticate("1111-2222", "1234"))
        self.assertTrue(self.atm.is_authorized)
        self.assertEqual(self.atm.current_card, "1111-2222")

        # TC-1.3: Однократный ввод неверного ПИН-кода
        self.assertFalse(self.atm.authenticate("1111-2222", "9999"))
        
        # TC-1.4: Двукратный ввод неверного ПИН-кода
        # (вызываем еще раз неверный пин, суммарно будет 2 ошибки)
        self.assertFalse(self.atm.authenticate("1111-2222", "8888"))
        
        # TC-1.5: Блокировка карты после 3-х ошибок подряд
        with self.assertRaises(CardBlockedError):
            self.atm.authenticate("1111-2222", "7777")
            
        # Проверяем, что при 4-й попытке карта стабильно заблокирована
        with self.assertRaises(CardBlockedError):
            self.atm.authenticate("1111-2222", "1234")

        # TC-1.6: Сброс счетчика неверного ввода при успехе
        # Проверим на второй карте "5555-6666"
        self.assertFalse(self.atm.authenticate("5555-6666", "9999")) # 1 ошибка
        self.assertFalse(self.atm.authenticate("5555-6666", "9999")) # 2 ошибки
        self.assertTrue(self.atm.authenticate("5555-6666", "0000"))  # Успех на 3-й раз
        
        # TC-1.7: Корректное завершение сессии
        self.atm.logout()
        self.assertFalse(self.atm.is_authorized)
        self.assertIsNone(self.atm.current_card)

    # =========================================================================
    # НАБОР №2: ПРОСМОТР И ВНЕСЕНИЕ НАЛИЧНЫХ
    # =========================================================================

    def test_suite_2_deposit(self):
        # Авторизуемся для тестов со счетом
        self.atm.authenticate("1111-2222", "1234")

        # TC-2.1: Просмотр начального баланса
        self.assertEqual(self.atm.check_balance(), 10000)

        # TC-2.2: Пополнение счета на стандартную сумму
        self.atm.deposit(5000)
        self.assertEqual(self.atm.check_balance(), 15000)

        # TC-2.3: Пополнение счета на минимальную сумму
        self.atm.deposit(100)
        self.assertEqual(self.atm.check_balance(), 15100)

        # TC-2.6: Негативный тест: Пополнение на нулевую сумму
        with self.assertRaises(InvalidAmountError):
            self.atm.deposit(0)

        # TC-2.7: Негативный тест: Пополнение на отрицательную сумму
        with self.assertRaises(InvalidAmountError):
            self.atm.deposit(-500)

    # =========================================================================
    # НАБОР №3: СНЯТИЕ НАЛИЧНЫХ И ОГРАНИЧЕНИЯ
    # =========================================================================

    def test_suite_3_withdraw(self):
        self.atm.authenticate("1111-2222", "1234")

        # TC-3.1: Успешное снятие допустимой суммы
        self.atm.withdraw(1000)
        self.assertEqual(self.atm.check_balance(), 9000)

        # TC-3.4: Тест на кратность минимальному номиналу (Успех)
        self.atm.withdraw(300)
        self.assertEqual(self.atm.check_balance(), 8700)

        # TC-3.5: Негативный тест: Нарушение кратности купюр (намеренно роняем тест)
        with self.assertRaises(InvalidAmountError):
            self.atm.withdraw(250)

        # TC-3.6: Снятие суммы, равной лимиту за операцию (50 000)
        # Сначала докинем денег, чтобы баланса хватило
        self.atm.deposit(50000)
        self.atm.withdraw(50000)

        # TC-3.7: Негативный тест: Превышение лимита одной операции
        with self.assertRaises(InvalidAmountError):
            self.atm.withdraw(50100)

        # TC-3.3: Негативный тест: Превышение баланса счета
        # Обнулим баланс для теста (сейчас там около 8700)
        current = self.atm.check_balance()
        self.atm.withdraw(current) 
        # TC-3.2: Проверка снятия в 0
        self.assertEqual(self.atm.check_balance(), 0)
        
        with self.assertRaises(InsufficientFundsError):
            self.atm.withdraw(100)

    # =========================================================================
    # НАБОР №4: ИЗМЕНЕНИЕ ПИН-КОДА И АУДИТ
    # =========================================================================

    def test_suite_4_services(self):
        self.atm.authenticate("1111-2222", "1234")

        # TC-4.5: Просмотр пустой истории операций
        self.assertEqual(len(self.atm.get_history()), 0)

        # TC-4.6, TC-4.7: Логирование операций
        self.atm.deposit(1000)
        self.atm.withdraw(500)
        history = self.atm.get_history()
        self.assertEqual(len(history), 2)
        self.assertIn("Пополнение", history[0])
        self.assertIn("Снятие", history[1])

        # TC-4.1: Успешная смена ПИН-кода
        self.assertTrue(self.atm.change_pin("1234", "5555", "5555"))
        # Проверяем, что старый пин больше не пускает, а новый пускает
        self.assertFalse(self.atm.authenticate("1111-2222", "1234"))
        self.assertTrue(self.atm.authenticate("1111-2222", "5555"))

        # TC-4.2: Негативный тест: Неверный текущий ПИН
        with self.assertRaises(ATMError):
            self.atm.change_pin("9999", "1111", "1111")

        # TC-4.3: Негативный тест: Рассогласование новых ПИН-кодов
        with self.assertRaises(ATMError):
            self.atm.change_pin("5555", "1111", "2222")

    # =========================================================================
    # НАБОР №5: ОТКАЗОУСТОЙЧИВОСТЬ И ОБРАБОТКА ТИПОВ ДАННЫХ
    # =========================================================================

    def test_suite_5_robustness(self):
        # TC-5.5: Попытка авторизации с несуществующей картой
        self.assertFalse(self.atm.authenticate("0000-0000", "1234"))

        self.atm.authenticate("1111-2222", "1234")
        
        # TC-5.1, TC-5.2: Передача некорректных типов (строки вместо чисел)
        with self.assertRaises(InvalidAmountError):
            self.atm.deposit("сто рублей")
            
        with self.assertRaises(InvalidAmountError):
            self.atm.withdraw("двести")

if __name__ == '__main__':
    unittest.main()