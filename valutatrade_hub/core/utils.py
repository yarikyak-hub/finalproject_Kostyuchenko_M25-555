import re
from typing import Union


def validate_currency_code(code: str) -> bool:
    """Валидация кода валюты"""
    if not isinstance(code, str):
        return False
    code = code.upper().strip()
    return bool(re.match(r'^[A-Z]{2,5}$', code))

def validate_amount(amount: Union[int, float]) -> bool:
    """Валидация суммы"""
    return isinstance(amount, (int, float)) and amount > 0

def convert_currency(amount: float, from_rate: float, to_rate: float) -> float:
    """Конвертация суммы из одной валюты в другую"""
    if from_rate <= 0 or to_rate <= 0:
        raise ValueError("Курсы валют должны быть положительными")
    return (amount * from_rate) / to_rate
