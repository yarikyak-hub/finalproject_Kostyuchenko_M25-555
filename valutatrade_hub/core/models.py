import hashlib
import secrets
from datetime import datetime
from typing import Dict

from ..core.exceptions import InsufficientFundsError


class User:
    def __init__(self, user_id: int, username: str, password: str):
        self._user_id = user_id
        self.username = username
        self._salt = secrets.token_hex(16)
        self._hashed_password = self._hash_password(password, self._salt)
        self._registration_date = datetime.now()
    
    @property
    def user_id(self) -> int:
        return self._user_id
    
    @property
    def username(self) -> str:
        return self._username
    
    @username.setter
    def username(self, value: str):
        if not value or not value.strip():
            raise ValueError("Имя пользователя не может быть пустым")
        self._username = value.strip()
    
    @property
    def registration_date(self) -> datetime:
        return self._registration_date
    
    def get_user_info(self) -> str:
        return (f"ID: {self._user_id}, "
                f"Имя: {self._username}, "
                f"Дата регистрации: {self._registration_date.strftime('%Y-%m-%d %H:%M')}")
    
    def change_password(self, new_password: str) -> None:
        if len(new_password) < 4:
            raise ValueError("Пароль должен содержать минимум 4 символа")
        self._salt = secrets.token_hex(16)
        self._hashed_password = self._hash_password(new_password, self._salt)
    
    def verify_password(self, password: str) -> bool:
        return self._hashed_password == self._hash_password(password, self._salt)
    
    @staticmethod
    def _hash_password(password: str, salt: str) -> str:
        return hashlib.sha256((password + salt).encode()).hexdigest()

class Wallet:
    def __init__(self, currency_code: str, balance: float = 0.0):
        self.currency_code = currency_code
        self.balance = balance
    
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
        if not isinstance(amount, (int, float)):
            raise TypeError("Сумма должна быть числом")
        if amount <= 0:
            raise ValueError("Сумма пополнения должна быть положительной")
        self.balance += amount
    
    def withdraw(self, amount: float) -> None:
        if not isinstance(amount, (int, float)):
            raise TypeError("Сумма должна быть числом")
        if amount <= 0:
            raise ValueError("Сумма снятия должна быть положительной")
        if amount > self.balance:
            raise InsufficientFundsError(self.balance, amount, self.currency_code)
        self.balance -= amount
    
    def get_balance_info(self) -> str:
        return f"Баланс: {self._balance:.2f} {self.currency_code}"

class Portfolio:
    def __init__(self, user_id: int):
        self._user_id = user_id
        self._wallets: Dict[str, Wallet] = {}
        # Создаем USD кошелек по умолчанию, но не добавляем если уже есть
        if 'USD' not in self._wallets:
            self._wallets['USD'] = Wallet('USD')
    
    @property
    def user_id(self) -> int:
        return self._user_id
    
    @property
    def wallets(self) -> Dict[str, Wallet]:
        return self._wallets.copy()
    
    def add_currency(self, currency_code: str) -> None:
        currency_code = currency_code.upper()
        if currency_code in self._wallets:
            # Если кошелек уже существует, просто игнорируем
            return
        self._wallets[currency_code] = Wallet(currency_code)
    
    def get_wallet(self, currency_code: str) -> Wallet:
        currency_code = currency_code.upper()
        if currency_code not in self._wallets:
            raise ValueError(f"Кошелёк с валютой {currency_code} не найден")
        return self._wallets[currency_code]
