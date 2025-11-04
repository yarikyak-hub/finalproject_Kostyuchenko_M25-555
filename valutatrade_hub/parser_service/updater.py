from datetime import datetime
from typing import Any, Dict, Optional

from .api_clients import CoinGeckoClient, ExchangeRateApiClient
from .config import config
from .storage import RateStorage


class RatesUpdater:
    """Координирует процесс обновления курсов валют"""
    
    def __init__(self):
        self.coingecko_client = CoinGeckoClient()
        self.exchangerate_client = ExchangeRateApiClient()
        self.storage = RateStorage()
        self.sources = {
            'coingecko': self.coingecko_client,
            'exchangerate': self.exchangerate_client
        }
    
    def run_update(self, source_filter: Optional[str] = None) -> Dict[str, Any]:
        """Запускает обновление курсов"""
        print("Starting rates update...")
        
        results = {
            'sources': [],
            'total_rates': 0,
            'successful_sources': 0,
            'errors': []
        }
        
        # Определяем какие источники обновлять
        sources_to_update = []
        if source_filter:
            if source_filter in self.sources:
                sources_to_update = [source_filter]
            else:
                raise ValueError(f"Unknown source: {source_filter}")
        else:
            sources_to_update = list(self.sources.keys())
        
        # Обновляем данные от каждого источника
        for source_name in sources_to_update:
            client = self.sources[source_name]
            
            try:
                source_data = client.fetch_rates()
                results['sources'].append(source_data)
                
                if source_data['success']:
                    results['successful_sources'] += 1
                    results['total_rates'] += len(source_data['rates'])
                    
                    # Сохраняем историческую запись
                    self.storage.save_historical_record(source_data)
                else:
                    results['errors'].append(f"{source_name}: {source_data.get('error', 'Unknown error')}")
                    
            except Exception as e:
                error_data = {
                    'success': False,
                    'error': str(e),
                    'source': source_name.capitalize()
                }
                results['sources'].append(error_data)
                results['errors'].append(f"{source_name}: {str(e)}")
        
        # Сохраняем объединенные текущие курсы
        if results['successful_sources'] > 0:
            self.storage.save_current_rates(results)
            print(f"Writing {results['total_rates']} rates to {config.RATES_FILE_PATH}...")
        
        # Формируем итоговый результат
        if results['errors']:
            result_message = f"Update completed with errors: {', '.join(results['errors'])}"
            results['success'] = False
        else:
            result_message = f"Update successful. Total rates updated: {results['total_rates']}. Last refresh: {datetime.utcnow().isoformat() + 'Z'}"
            results['success'] = True
        
        results['message'] = result_message
        print(result_message)
        
        return results
    
    def get_update_status(self) -> Dict[str, Any]:
        """Возвращает статус последнего обновления"""
        current_rates = self.storage.load_current_rates()
        
        return {
            'last_refresh': current_rates.get('last_refresh'),
            'total_pairs': len(current_rates.get('pairs', {})),
            'cache_valid': self.storage.is_cache_valid(),
            'cache_ttl_seconds': config.CACHE_TTL
        }
