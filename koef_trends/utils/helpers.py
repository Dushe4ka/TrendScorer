"""
Вспомогательные функции для TrendScorer
"""

import asyncio
from datetime import datetime, date
from typing import List, Dict, Any, Optional

def format_date(date_obj) -> str:
    """Форматирование даты в ISO строку"""
    if isinstance(date_obj, datetime):
        return date_obj.isoformat()
    elif isinstance(date_obj, date):
        return date_obj.isoformat()
    return str(date_obj)

def safe_get(data: Dict[str, Any], key: str, default: Any = None) -> Any:
    """Безопасное получение значения из словаря"""
    return data.get(key, default)

def chunk_list(lst: List[Any], chunk_size: int) -> List[List[Any]]:
    """Разделение списка на чанки"""
    return [lst[i:i + chunk_size] for i in range(0, len(lst), chunk_size)]

async def run_with_retry(func, max_retries: int = 3, delay: float = 1.0):
    """Выполнение функции с повторными попытками"""
    for attempt in range(max_retries):
        try:
            return await func()
        except Exception as e:
            if attempt == max_retries - 1:
                raise e
            await asyncio.sleep(delay * (2 ** attempt))
