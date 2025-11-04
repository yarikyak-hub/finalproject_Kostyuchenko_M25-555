import threading
from datetime import datetime
from typing import Optional

from .config import config
from .updater import RatesUpdater


class RateScheduler:
    """Планировщик периодического обновления курсов валют"""
    
    def __init__(self):
        self.updater = RatesUpdater()
        self._scheduler_thread: Optional[threading.Thread] = None
        self._stop_event = threading.Event()
        self._last_update: Optional[datetime] = None
        self.update_interval = config.CACHE_TTL  # Используем TTL из конфигурации
    
    def start(self) -> None:
        """Запускает фоновое обновление курсов"""
        if self._scheduler_thread and self._scheduler_thread.is_alive():
            print("Планировщик уже запущен")
            return
        
        self._stop_event.clear()
        self._scheduler_thread = threading.Thread(
            target=self._run_scheduler, 
            daemon=True,
            name="RateScheduler"
        )
        self._scheduler_thread.start()
        print(f"Планировщик запущен. Интервал обновления: {self.update_interval} секунд")
    
    def stop(self) -> None:
        """Останавливает фоновое обновление"""
        self._stop_event.set()
        if self._scheduler_thread:
            self._scheduler_thread.join(timeout=5)
        print("Планировщик остановлен")
    
    def _run_scheduler(self) -> None:
        """Основной цикл планировщика"""
        print("Фоновое обновление курсов запущено...")
        
        while not self._stop_event.is_set():
            try:
                # Выполняем обновление
                result = self.updater.run_update()
                self._last_update = datetime.now()
                
                if result['success']:
                    print(f"Автообновление: {result['message']}")
                else:
                    print(f"Автообновление: {result['message']}")
                
                # Ждем до следующего обновления
                self._stop_event.wait(self.update_interval)
                
            except Exception as e:
                print(f"Ошибка в планировщике: {e}")
                # Ждем 60 секунд перед повторной попыткой при ошибке
                self._stop_event.wait(60)
    
    def get_status(self) -> dict:
        """Возвращает статус планировщика"""
        status = {
            'running': self._scheduler_thread and self._scheduler_thread.is_alive(),
            'update_interval_seconds': self.update_interval,
            'last_update': self._last_update.isoformat() if self._last_update else None
        }
        
        if self._last_update:
            status['minutes_since_last_update'] = (
                (datetime.now() - self._last_update).total_seconds() / 60
            )
        
        return status
    
    def force_update(self) -> dict:
        """Принудительное обновление курсов"""
        try:
            result = self.updater.run_update()
            self._last_update = datetime.now()
            return result
        except Exception as e:
            return {
                'success': False,
                'message': f'Ошибка принудительного обновления: {str(e)}'
            }


# Глобальный экземпляр планировщика
_scheduler_instance: Optional[RateScheduler] = None


def get_scheduler() -> RateScheduler:
    """Возвращает глобальный экземпляр планировщика (singleton)"""
    global _scheduler_instance
    if _scheduler_instance is None:
        _scheduler_instance = RateScheduler()
    return _scheduler_instance


def start_scheduler() -> bool:
    """Запускает глобальный планировщик"""
    try:
        scheduler = get_scheduler()
        scheduler.start()
        return True
    except Exception as e:
        print(f"Ошибка при запуске планировщика: {e}")
        return False


def stop_scheduler() -> bool:
    """Останавливает глобальный планировщик"""
    try:
        scheduler = get_scheduler()
        scheduler.stop()
        return True
    except Exception as e:
        print(f"Ошибка при остановке планировщика: {e}")
        return False


def get_scheduler_status() -> dict:
    """Возвращает статус глобального планировщика"""
    try:
        scheduler = get_scheduler()
        return scheduler.get_status()
    except Exception as e:
        return {
            'running': False,
            'error': str(e)
        }
