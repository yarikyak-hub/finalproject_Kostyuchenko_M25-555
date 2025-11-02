import hashlib
import secrets
from datetime import datetime

class User:
    def __init__(self, user_id: int, username: str, password: str):
        self._user_id = user_id
        self.username = username  # Используем сеттер для проверки
        self._salt = secrets.token_hex(16)
        self._hashed_password = self._hash_password(password, self._salt)
        self._registration_date = datetime.now()
    
    # Геттеры
    @property
    def user_id(self) -> int:
        return self._user_id
    
    @property
    def username(self) -> str:
        return self._username
    
    @property
    def registration_date(self) -> datetime:
        return self._registration_date
    
    # Сеттер для username с проверкой
    @username.setter
    def username(self, value: str):
        if not value or not value.strip():
            raise ValueError("Имя пользователя не может быть пустым")
        self._username = value.strip()
    
    def get_user_info(self) -> str:
        """Возвращает информацию о пользователе (без пароля)"""
        return (f"ID: {self._user_id}, "
                f"Имя: {self._username}, "
                f"Дата регистрации: {self._registration_date.strftime('%Y-%m-%d %H:%M')}")
    
    def change_password(self, new_password: str) -> None:
        """Изменяет пароль с проверкой длины и хешированием"""
        if len(new_password) < 4:
            raise ValueError("Пароль должен содержать минимум 4 символа")
        
        self._salt = secrets.token_hex(16)  # Генерируем новую соль
        self._hashed_password = self._hash_password(new_password, self._salt)
    
    def verify_password(self, password: str) -> bool:
        """Проверяет совпадение пароля"""
        return self._hashed_password == self._hash_password(password, self._salt)
    
    @staticmethod
    def _hash_password(password: str, salt: str) -> str:
        """Хеширует пароль с использованием соли"""
        return hashlib.sha256((password + salt).encode()).hexdigest()

class Wallet:
    def __init__(self, currency_code: str, balance: float = 0.0):
        self.currency_code = currency_code
        self.balance = balance  # Используем сеттер для проверки
    
    @property
    def balance(self) -> float:
        return self._balance
    
    @balance.setter
    def balance(self, value: float):
        if not isinstance(value, (int, float)):
            raise TypeError("Баланс должен быть числом")
        if value < 0:
            raise ValueError("Баланс не может быть отрицательным")
        self._balance = float(value)
    
    def deposit(self, amount: float) -> None:
        """Пополнение баланса"""
        if not isinstance(amount, (int, float)):
            raise TypeError("Сумма должна быть числом")
        if amount <= 0:
            raise ValueError("Сумма пополнения должна быть положительной")
        
        self.balance += amount
    
    def withdraw(self, amount: float) -> bool:
        """Снятие средств с проверкой достаточности баланса"""
        if not isinstance(amount, (int, float)):
            raise TypeError("Сумма должна быть числом")
        if amount <= 0:
            raise ValueError("Сумма снятия должна быть положительной")
        if amount > self.balance:
            return False
        
        self.balance -= amount
        return True
    
    def get_balance_info(self) -> str:
        """Информация о текущем балансе"""
        return f"Баланс: {self._balance:.2f} {self.currency_code}"

from typing import Dict
from models import Wallet, User  # Предполагаем, что классы Wallet и User уже определены

class Portfolio:
    # Фиксированные курсы валют для упрощения
    exchange_rates = {
        'USD': 1.0,
        'EUR': 0.85,
        'BTC': 0.000025,
        'ETH': 0.0004
    }
    
    def __init__(self, user: User):
        self._user = user
        self._wallets: Dict[str, Wallet] = {}
        
        # Создаем USD кошелек по умолчанию
        self.add_currency('USD')
    
    @property
    def user(self) -> User:
        """Геттер для объекта пользователя"""
        return self._user
    
    @property
    def wallets(self) -> Dict[str, Wallet]:
        """Геттер, возвращающий копию словаря кошельков"""
        return self._wallets.copy()
    
    def add_currency(self, currency_code: str) -> None:
        """Добавляет новый кошелёк в портфель"""
        if not isinstance(currency_code, str) or not currency_code:
            raise ValueError("Код валюты должен быть непустой строкой")
        
        currency_code = currency_code.upper()
        
        if currency_code in self._wallets:
            raise ValueError(f"Кошелёк с валютой {currency_code} уже существует")
        
        self._wallets[currency_code] = Wallet(currency_code)
    
    def get_wallet(self, currency_code: str) -> Wallet:
        """Возвращает объект Wallet по коду валюты"""
        currency_code = currency_code.upper()
        
        if currency_code not in self._wallets:
            raise ValueError(f"Кошелёк с валютой {currency_code} не найден")
        
        return self._wallets[currency_code]
    
    def get_total_value(self, base_currency: str = 'USD') -> float:
        """Возвращает общую стоимость всех валют в базовой валюте"""
        base_currency = base_currency.upper()
        
        if base_currency not in self.exchange_rates:
            raise ValueError(f"Курс для валюты {base_currency} не известен")
        
        total_value = 0.0
        
        for currency_code, wallet in self._wallets.items():
            if currency_code in self.exchange_rates:
                # Конвертируем баланс в базовую валюту
                rate_to_usd = self.exchange_rates[currency_code]
                rate_from_usd_to_base = 1 / self.exchange_rates[base_currency]
                value_in_base = wallet.balance * rate_to_usd * rate_from_usd_to_base
                total_value += value_in_base
        
        return total_value
    
    def buy_currency(self, target_currency: str, amount: float, price: float) -> bool:
        """Покупка валюты (списание с USD, пополнение целевой валюты)"""
        target_currency = target_currency.upper()
        
        try:
            usd_wallet = self.get_wallet('USD')
            target_wallet = self.get_wallet(target_currency)
        except ValueError:
            return False
        
        total_cost = amount * price
        
        # Проверяем достаточно ли средств в USD кошельке
        if usd_wallet.balance < total_cost:
            return False
        
        # Списываем с USD кошелька
        if not usd_wallet.withdraw(total_cost):
            return False
        
        # Пополняем целевой кошелек
        target_wallet.deposit(amount)
        return True
    
    def sell_currency(self, target_currency: str, amount: float, price: float) -> bool:
        """Продажа валюты (списание целевой валюты, пополнение USD)"""
        target_currency = target_currency.upper()
        
        try:
            usd_wallet = self.get_wallet('USD')
            target_wallet = self.get_wallet(target_currency)
        except ValueError:
            return False
        
        # Проверяем достаточно ли целевой валюты
        if target_wallet.balance < amount:
            return False
        
        # Списываем целевую валюту
        if not target_wallet.withdraw(amount):
            return False
        
        # Пополняем USD кошелек
        usd_income = amount * price
        usd_wallet.deposit(usd_income)
        return True
