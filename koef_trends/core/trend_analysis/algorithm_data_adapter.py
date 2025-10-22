import asyncio
import logging
from datetime import datetime, date, timedelta
from typing import List, Dict, Any, Optional, Tuple
import numpy as np
from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase, AsyncIOMotorCollection
from pymongo.errors import ConnectionFailure, OperationFailure
from bson import ObjectId
import os
from dotenv import load_dotenv

# Импортируем наши модули
from .trend_data_provider import TrendDataProvider

# Загружаем переменные окружения
load_dotenv()

# Настройка логирования
logger = logging.getLogger(__name__)


class AlgorithmDataAdapter:
    """Адаптер для предоставления данных алгоритмам анализа трендов"""
    
    def __init__(self, connection_string: str = None):
        """
        Инициализация адаптера для алгоритмов
        
        Args:
            connection_string: Строка подключения к MongoDB
        """
        self.connection_string = connection_string or os.getenv('MONGODB_URL', 'mongodb://localhost:27017')
        self.trend_data_provider = TrendDataProvider(connection_string)
        
    async def connect(self):
        """Подключение к MongoDB"""
        await self.trend_data_provider.connect()
        logger.info("Адаптер для алгоритмов подключен")
    
    async def disconnect(self):
        """Отключение от MongoDB"""
        await self.trend_data_provider.disconnect()
        logger.info("Адаптер для алгоритмов отключен")
    
    async def get_data_for_z_score(self, word: str, days_back: int = 30, window_size: int = 7) -> Dict[str, Any]:
        """
        Получение данных для алгоритма Z-Score
        
        Args:
            word: Слово для анализа
            days_back: Количество дней назад
            window_size: Размер окна для расчета
            
        Returns:
            Словарь с данными для Z-Score
        """
        try:
            # Получаем временной ряд
            dates, values = await self.trend_data_provider.get_word_timeseries(word, days_back)
            
            if len(values) < window_size:
                logger.warning(f"Недостаточно данных для Z-Score анализа слова '{word}': {len(values)} < {window_size}")
                return {
                    'word': word,
                    'success': False,
                    'error': 'Недостаточно данных',
                    'data_points': len(values),
                    'required_points': window_size
                }
            
            # Конвертируем в numpy array для удобства вычислений
            data = np.array(values, dtype=float)
            
            # Рассчитываем скользящее среднее и стандартное отклонение
            rolling_mean = []
            rolling_std = []
            z_scores = []
            
            for i in range(window_size - 1, len(data)):
                window_data = data[i - window_size + 1:i + 1]
                mean = np.mean(window_data)
                std = np.std(window_data, ddof=1) if len(window_data) > 1 else 0
                
                rolling_mean.append(mean)
                rolling_std.append(std)
                
                # Z-Score для текущего значения
                if std > 0:
                    z_score = (data[i] - mean) / std
                else:
                    z_score = 0
                z_scores.append(z_score)
            
            # Подготавливаем данные для возврата
            result = {
                'word': word,
                'success': True,
                'dates': dates[window_size - 1:],  # Даты, соответствующие рассчитанным значениям
                'values': values[window_size - 1:],  # Исходные значения
                'rolling_mean': rolling_mean,
                'rolling_std': rolling_std,
                'z_scores': z_scores,
                'window_size': window_size,
                'total_data_points': len(values),
                'calculated_points': len(z_scores)
            }
            
            logger.info(f"Подготовлены данные для Z-Score анализа слова '{word}': {len(z_scores)} точек")
            return result
            
        except Exception as e:
            logger.error(f"Ошибка при подготовке данных для Z-Score слова '{word}': {e}")
            return {
                'word': word,
                'success': False,
                'error': str(e)
            }
    
    async def get_data_for_ewma(self, word: str, days_back: int = 30, alpha: float = 0.3) -> Dict[str, Any]:
        """
        Получение данных для алгоритма EWMA (Exponentially Weighted Moving Average)
        
        Args:
            word: Слово для анализа
            days_back: Количество дней назад
            alpha: Коэффициент сглаживания (0 < alpha <= 1)
            
        Returns:
            Словарь с данными для EWMA
        """
        try:
            # Получаем временной ряд
            dates, values = await self.trend_data_provider.get_word_timeseries(word, days_back)
            
            if len(values) < 2:
                logger.warning(f"Недостаточно данных для EWMA анализа слова '{word}': {len(values)} < 2")
                return {
                    'word': word,
                    'success': False,
                    'error': 'Недостаточно данных',
                    'data_points': len(values),
                    'required_points': 2
                }
            
            # Конвертируем в numpy array
            data = np.array(values, dtype=float)
            
            # Рассчитываем EWMA
            ewma_values = []
            ewma_values.append(data[0])  # Первое значение
            
            for i in range(1, len(data)):
                ewma = alpha * data[i] + (1 - alpha) * ewma_values[-1]
                ewma_values.append(ewma)
            
            # Рассчитываем отклонения от EWMA
            deviations = data - np.array(ewma_values)
            
            result = {
                'word': word,
                'success': True,
                'dates': dates,
                'values': values,
                'ewma_values': ewma_values,
                'deviations': deviations.tolist(),
                'alpha': alpha,
                'total_data_points': len(values)
            }
            
            logger.info(f"Подготовлены данные для EWMA анализа слова '{word}': {len(ewma_values)} точек")
            return result
            
        except Exception as e:
            logger.error(f"Ошибка при подготовке данных для EWMA слова '{word}': {e}")
            return {
                'word': word,
                'success': False,
                'error': str(e)
            }
    
    async def get_data_for_burst_detection(self, word: str, days_back: int = 30, threshold_multiplier: float = 2.0) -> Dict[str, Any]:
        """
        Получение данных для алгоритма обнаружения всплесков (Burst Detection)
        
        Args:
            word: Слово для анализа
            days_back: Количество дней назад
            threshold_multiplier: Множитель для порога обнаружения
            
        Returns:
            Словарь с данными для Burst Detection
        """
        try:
            # Получаем временной ряд
            dates, values = await self.trend_data_provider.get_word_timeseries(word, days_back)
            
            if len(values) < 7:  # Минимум неделя данных
                logger.warning(f"Недостаточно данных для Burst Detection анализа слова '{word}': {len(values)} < 7")
                return {
                    'word': word,
                    'success': False,
                    'error': 'Недостаточно данных',
                    'data_points': len(values),
                    'required_points': 7
                }
            
            # Конвертируем в numpy array
            data = np.array(values, dtype=float)
            
            # Рассчитываем базовую статистику
            mean_value = np.mean(data)
            std_value = np.std(data, ddof=1) if len(data) > 1 else 0
            
            # Порог для обнаружения всплесков
            threshold = mean_value + (threshold_multiplier * std_value)
            
            # Находим всплески
            bursts = []
            for i, value in enumerate(data):
                if value > threshold:
                    bursts.append({
                        'date': dates[i],
                        'value': value,
                        'threshold': threshold,
                        'excess': value - threshold,
                        'index': i
                    })
            
            # Рассчитываем интенсивность всплесков
            burst_intensity = []
            for i, value in enumerate(data):
                if value > threshold:
                    intensity = (value - threshold) / threshold if threshold > 0 else 0
                else:
                    intensity = 0
                burst_intensity.append(intensity)
            
            result = {
                'word': word,
                'success': True,
                'dates': dates,
                'values': values,
                'mean': mean_value,
                'std': std_value,
                'threshold': threshold,
                'threshold_multiplier': threshold_multiplier,
                'bursts': bursts,
                'burst_intensity': burst_intensity,
                'total_bursts': len(bursts),
                'total_data_points': len(values)
            }
            
            logger.info(f"Подготовлены данные для Burst Detection анализа слова '{word}': {len(bursts)} всплесков")
            return result
            
        except Exception as e:
            logger.error(f"Ошибка при подготовке данных для Burst Detection слова '{word}': {e}")
            return {
                'word': word,
                'success': False,
                'error': str(e)
            }
    
    async def get_data_for_trend_coefficient(self, word: str, days_back: int = 30) -> Dict[str, Any]:
        """
        Получение данных для расчета коэффициента тренда
        
        Args:
            word: Слово для анализа
            days_back: Количество дней назад
            
        Returns:
            Словарь с данными для расчета тренда
        """
        try:
            # Получаем временной ряд
            dates, values = await self.trend_data_provider.get_word_timeseries(word, days_back)
            
            if len(values) < 3:
                logger.warning(f"Недостаточно данных для расчета тренда слова '{word}': {len(values)} < 3")
                return {
                    'word': word,
                    'success': False,
                    'error': 'Недостаточно данных',
                    'data_points': len(values),
                    'required_points': 3
                }
            
            # Конвертируем в numpy array
            data = np.array(values, dtype=float)
            
            # Рассчитываем линейный тренд (простая линейная регрессия)
            x = np.arange(len(data))
            
            # Коэффициенты линейной регрессии
            n = len(data)
            sum_x = np.sum(x)
            sum_y = np.sum(data)
            sum_xy = np.sum(x * data)
            sum_x2 = np.sum(x * x)
            
            # Наклон (slope) и пересечение (intercept)
            slope = (n * sum_xy - sum_x * sum_y) / (n * sum_x2 - sum_x * sum_x)
            intercept = (sum_y - slope * sum_x) / n
            
            # Рассчитываем трендовые значения
            trend_values = slope * x + intercept
            
            # Рассчитываем отклонения от тренда
            deviations = data - trend_values
            
            # Коэффициент детерминации (R²)
            ss_res = np.sum((data - trend_values) ** 2)
            ss_tot = np.sum((data - np.mean(data)) ** 2)
            r_squared = 1 - (ss_res / ss_tot) if ss_tot > 0 else 0
            
            # Направление тренда
            trend_direction = "возрастающий" if slope > 0 else "убывающий" if slope < 0 else "стабильный"
            
            result = {
                'word': word,
                'success': True,
                'dates': dates,
                'values': values,
                'trend_values': trend_values.tolist(),
                'deviations': deviations.tolist(),
                'slope': slope,
                'intercept': intercept,
                'r_squared': r_squared,
                'trend_direction': trend_direction,
                'total_data_points': len(values)
            }
            
            logger.info(f"Подготовлены данные для расчета тренда слова '{word}': наклон={slope:.4f}, R²={r_squared:.4f}")
            return result
            
        except Exception as e:
            logger.error(f"Ошибка при подготовке данных для расчета тренда слова '{word}': {e}")
            return {
                'word': word,
                'success': False,
                'error': str(e)
            }
    
    async def get_batch_data_for_algorithms(self, words: List[str], algorithm: str, **kwargs) -> Dict[str, Any]:
        """
        Получение данных для нескольких слов для конкретного алгоритма
        
        Args:
            words: Список слов
            algorithm: Название алгоритма ('z_score', 'ewma', 'burst_detection', 'trend_coefficient')
            **kwargs: Дополнительные параметры для алгоритма
            
        Returns:
            Словарь с данными для всех слов
        """
        try:
            results = {}
            
            for word in words:
                try:
                    if algorithm == 'z_score':
                        data = await self.get_data_for_z_score(word, **kwargs)
                    elif algorithm == 'ewma':
                        data = await self.get_data_for_ewma(word, **kwargs)
                    elif algorithm == 'burst_detection':
                        data = await self.get_data_for_burst_detection(word, **kwargs)
                    elif algorithm == 'trend_coefficient':
                        data = await self.get_data_for_trend_coefficient(word, **kwargs)
                    else:
                        data = {
                            'word': word,
                            'success': False,
                            'error': f'Неизвестный алгоритм: {algorithm}'
                        }
                    
                    results[word] = data
                    
                except Exception as e:
                    logger.error(f"Ошибка при обработке слова '{word}' для алгоритма '{algorithm}': {e}")
                    results[word] = {
                        'word': word,
                        'success': False,
                        'error': str(e)
                    }
            
            # Статистика обработки
            successful = sum(1 for data in results.values() if data.get('success', False))
            failed = len(results) - successful
            
            batch_result = {
                'algorithm': algorithm,
                'total_words': len(words),
                'successful': successful,
                'failed': failed,
                'success_rate': round((successful / len(words)) * 100, 2) if words else 0,
                'results': results
            }
            
            logger.info(f"Обработано {len(words)} слов для алгоритма '{algorithm}': {successful} успешно, {failed} с ошибками")
            return batch_result
            
        except Exception as e:
            logger.error(f"Ошибка при пакетной обработке для алгоритма '{algorithm}': {e}")
            return {
                'algorithm': algorithm,
                'error': str(e),
                'results': {}
            }
    
    async def get_algorithm_ready_words(self, min_data_points: int = 7, days_back: int = 30) -> List[str]:
        """
        Получение слов, готовых для анализа алгоритмами
        
        Args:
            min_data_points: Минимальное количество точек данных
            days_back: Количество дней назад для проверки
            
        Returns:
            Список слов, готовых для анализа
        """
        try:
            # Получаем активные слова
            active_words = await self.trend_data_provider.get_words_with_recent_activity(
                days_back=days_back, 
                min_activity=1
            )
            
            # Фильтруем слова с достаточным количеством данных
            ready_words = []
            
            for word in active_words:
                try:
                    # Получаем временной ряд
                    dates, values = await self.trend_data_provider.get_word_timeseries(word, days_back)
                    
                    # Проверяем количество данных
                    if len(values) >= min_data_points:
                        # Проверяем, что есть вариация в данных
                        if len(set(values)) > 1:  # Есть разные значения
                            ready_words.append(word)
                            
                except Exception as e:
                    logger.warning(f"Ошибка при проверке слова '{word}': {e}")
                    continue
            
            logger.info(f"Найдено {len(ready_words)} слов, готовых для анализа алгоритмами")
            return ready_words
            
        except Exception as e:
            logger.error(f"Ошибка при получении слов для алгоритмов: {e}")
            return []


# Функции для удобного использования
async def get_algorithm_data_adapter(connection_string: str = None) -> AlgorithmDataAdapter:
    """
    Получение адаптера данных для алгоритмов
    
    Args:
        connection_string: Строка подключения к MongoDB
        
    Returns:
        Экземпляр AlgorithmDataAdapter
    """
    adapter = AlgorithmDataAdapter(connection_string)
    await adapter.connect()
    return adapter


if __name__ == "__main__":
    # Настройка логирования
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    # Пример использования
    async def main():
        try:
            adapter = await get_algorithm_data_adapter()
            
            # Получаем слова для анализа
            ready_words = await adapter.get_algorithm_ready_words()
            print(f"Слова для анализа: {ready_words[:5]}")  # Показываем первые 5
            
            if ready_words:
                word = ready_words[0]
                
                # Тестируем разные алгоритмы
                print(f"\nАнализ слова '{word}':")
                
                # Z-Score
                z_score_data = await adapter.get_data_for_z_score(word, days_back=14)
                print(f"Z-Score: {z_score_data.get('success', False)}")
                
                # EWMA
                ewma_data = await adapter.get_data_for_ewma(word, days_back=14)
                print(f"EWMA: {ewma_data.get('success', False)}")
                
                # Burst Detection
                burst_data = await adapter.get_data_for_burst_detection(word, days_back=14)
                print(f"Burst Detection: {burst_data.get('success', False)}")
                
                # Trend Coefficient
                trend_data = await adapter.get_data_for_trend_coefficient(word, days_back=14)
                print(f"Trend Coefficient: {trend_data.get('success', False)}")
            
        except Exception as e:
            logger.error(f"Ошибка в main: {e}")
        finally:
            await adapter.disconnect()
    
    asyncio.run(main())

