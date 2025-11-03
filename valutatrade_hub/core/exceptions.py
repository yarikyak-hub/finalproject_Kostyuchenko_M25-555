class InsufficientFundsError(Exception):
    """Недостаточно средств"""
    def __init__(self, available: float, required: float, code: str):
        super().__init__(f"Недостаточно средств: доступно {available:.2f} {code}, требуется {required:.2f} {code}")

class CurrencyNotFoundError(Exception):
    """Неизвестная валюта"""
    def __init__(self, code: str):
        super().__init__(f"Неизвестная валюта '{code}'")

class ApiRequestError(Exception):
    """Сбой внешнего API"""
    def __init__(self, reason: str = "неизвестная ошибка"):
        super().__init__(f"Ошибка при обращении к внешнему API: {reason}")
