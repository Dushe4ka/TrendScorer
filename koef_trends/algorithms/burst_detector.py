"""
Модуль для обнаружения всплесков (burst detection) в временных рядах
Собственная реализация алгоритма обнаружения аномальных всплесков частотности
без использования внешних библиотек с ошибками.
"""

import numpy as np
from typing import List, Dict, Union, Optional, Tuple
from datetime import datetime, timedelta
import logging

# Настройка логирования
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class BurstDetector:
    """Детектор всплесков для анализа трендов ключевых слов"""
    
    def __init__(self):
        self.default_threshold_multiplier = 2.0  # Множитель для порога (2 стандартных отклонения)
        self.min_burst_duration = 1  # Минимальная длительность всплеска в днях
        self.max_burst_duration = 30  # Максимальная длительность всплеска в днях
    
    def detect_burst(self, 
                     frequencies: List[float], 
                     threshold_multiplier: Optional[float] = None,
                     window_size: Optional[int] = None) -> Dict[str, Union[float, bool, int, str]]:
        """
        Обнаруживает всплески частотности в временном ряду
        
        Args:
            frequencies: список частотностей (упоминаний) по времени
            threshold_multiplier: множитель для порога (стандартные отклонения)
            window_size: размер окна для расчета статистик
            
        Returns:
            dict с результатами детекции всплесков
        """
        if not frequencies or len(frequencies) < 3:
            return {
                "burst_score": 0.0,
                "is_burst": False,
                "burst_intensity": 0.0,
                "burst_factor": 1.0,
                "threshold": 0.0,
                "current_value": frequencies[-1] if frequencies else 0,
                "burst_duration": 0,
                "status": "insufficient_data",
                "data_points": len(frequencies)
            }
        
        try:
            # Устанавливаем параметры по умолчанию
            if threshold_multiplier is None:
                threshold_multiplier = self.default_threshold_multiplier
            
            if window_size is None:
                window_size = min(len(frequencies) - 1, 14)  # По умолчанию 14 дней или меньше
            
            # Проверяем достаточность данных
            if len(frequencies) < window_size + 1:
                window_size = len(frequencies) - 1
            
            # Разделяем данные на исторические и текущие
            historical_data = frequencies[-window_size-1:-1]
            current_value = frequencies[-1]
            
            # Вычисляем статистики исторических данных
            mean_value = np.mean(historical_data)
            std_value = np.std(historical_data, ddof=1)
            
            # Проверяем на нулевое стандартное отклонение
            if std_value == 0:
                return {
                    "burst_score": 0.0,
                    "is_burst": False,
                    "burst_intensity": 0.0,
                    "burst_factor": 1.0,
                    "threshold": mean_value,
                    "current_value": current_value,
                    "burst_duration": 0,
                    "status": "no_variance",
                    "data_points": len(frequencies)
                }
            
            # Вычисляем пороговое значение
            threshold = mean_value + (threshold_multiplier * std_value)
            
            # Проверяем, является ли текущее значение всплеском
            is_burst = current_value > threshold
            
            if is_burst:
                # Вычисляем интенсивность всплеска
                burst_intensity = (current_value - mean_value) / std_value
                burst_factor = current_value / mean_value if mean_value > 0 else 1.0
                
                # Нормализуем burst score (0-10 шкала)
                burst_score = min(10.0, burst_intensity / 2.0)
                
                # Вычисляем длительность текущего всплеска
                burst_duration = self._calculate_burst_duration(frequencies, threshold)
                
            else:
                burst_intensity = 0.0
                burst_factor = 1.0
                burst_score = 0.0
                burst_duration = 0
            
            return {
                "burst_score": round(burst_score, 3),
                "is_burst": is_burst,
                "burst_intensity": round(burst_intensity, 3),
                "burst_factor": round(burst_factor, 3),
                "threshold": round(threshold, 3),
                "current_value": current_value,
                "historical_mean": round(mean_value, 3),
                "historical_std": round(std_value, 3),
                "burst_duration": burst_duration,
                "threshold_multiplier": threshold_multiplier,
                "window_size": window_size,
                "data_points": len(frequencies),
                "status": "success"
            }
            
        except Exception as e:
            logger.error(f"Ошибка при обнаружении всплеска: {e}")
            return {
                "burst_score": 0.0,
                "is_burst": False,
                "burst_intensity": 0.0,
                "burst_factor": 1.0,
                "threshold": 0.0,
                "current_value": frequencies[-1] if frequencies else 0,
                "burst_duration": 0,
                "status": f"error: {str(e)}",
                "data_points": len(frequencies)
            }
    
    def detect_multiple_bursts(self, 
                              frequencies: List[float], 
                              threshold_multiplier: float = 2.0,
                              min_gap: int = 2) -> List[Dict[str, Union[int, float, bool]]]:
        """
        Обнаруживает все всплески в временном ряду
        
        Args:
            frequencies: список частотностей
            threshold_multiplier: множитель для порога
            min_gap: минимальный промежуток между всплесками
            
        Returns:
            список обнаруженных всплесков
        """
        if len(frequencies) < 5:
            return []
        
        try:
            bursts = []
            i = 0
            
            while i < len(frequencies) - 4:
                # Берем окно данных для анализа
                window_start = max(0, i - 7)
                window_end = min(len(frequencies), i + 8)
                window_data = frequencies[window_start:window_end]
                
                # Исключаем текущую точку из исторических данных
                historical_data = [f for j, f in enumerate(window_data) 
                                 if window_start + j != i]
                
                if len(historical_data) < 3:
                    i += 1
                    continue
                
                current_value = frequencies[i]
                mean_value = np.mean(historical_data)
                std_value = np.std(historical_data, ddof=1)
                
                if std_value == 0:
                    i += 1
                    continue
                
                threshold = mean_value + (threshold_multiplier * std_value)
                
                if current_value > threshold:
                    # Начинаем новый всплеск
                    burst_start = i
                    burst_peak = current_value
                    burst_peak_pos = i
                    
                    # Продолжаем всплеск пока значение превышает порог
                    j = i + 1
                    while j < len(frequencies):
                        # Пересчитываем статистики для каждого нового значения
                        if j < len(frequencies) - 1:
                            new_historical = [f for k, f in enumerate(frequencies[max(0, j-7):j+1]) 
                                            if max(0, j-7) + k != j]
                            if len(new_historical) >= 3:
                                new_mean = np.mean(new_historical)
                                new_std = np.std(new_historical, ddof=1)
                                if new_std > 0:
                                    new_threshold = new_mean + (threshold_multiplier * new_std)
                                    if frequencies[j] <= new_threshold:
                                        break
                        
                        if frequencies[j] > burst_peak:
                            burst_peak = frequencies[j]
                            burst_peak_pos = j
                        
                        j += 1
                    
                    burst_end = j - 1
                    burst_duration = burst_end - burst_start + 1
                    
                    # Проверяем минимальную длительность
                    if burst_duration >= self.min_burst_duration:
                        burst_intensity = (burst_peak - mean_value) / std_value
                        burst_factor = burst_peak / mean_value if mean_value > 0 else 1.0
                        
                        bursts.append({
                            "start": burst_start,
                            "end": burst_end,
                            "duration": burst_duration,
                            "peak_value": burst_peak,
                            "peak_position": burst_peak_pos,
                            "burst_intensity": round(burst_intensity, 3),
                            "burst_factor": round(burst_factor, 3),
                            "threshold": round(threshold, 3)
                        })
                        
                        # Пропускаем период всплеска
                        i = burst_end + min_gap
                    else:
                        i += 1
                else:
                    i += 1
            
            return bursts
            
        except Exception as e:
            logger.error(f"Ошибка при обнаружении множественных всплесков: {e}")
            return []
    
    def _calculate_burst_duration(self, frequencies: List[float], threshold: float) -> int:
        """Вычисляет длительность текущего всплеска"""
        duration = 0
        
        # Идем назад от последнего значения
        for i in range(len(frequencies) - 1, -1, -1):
            if frequencies[i] > threshold:
                duration += 1
            else:
                break
        
        return duration
    
    def analyze_burst_patterns(self, 
                              frequencies: List[float], 
                              threshold_multiplier: float = 2.0) -> Dict[str, Union[int, float, str]]:
        """
        Анализирует паттерны всплесков в данных
        
        Args:
            frequencies: список частотностей
            threshold_multiplier: множитель для порога
            
        Returns:
            dict с анализом паттернов всплесков
        """
        try:
            bursts = self.detect_multiple_bursts(frequencies, threshold_multiplier)
            
            if not bursts:
                return {
                    "total_bursts": 0,
                    "avg_duration": 0.0,
                    "avg_intensity": 0.0,
                    "avg_factor": 1.0,
                    "burst_frequency": 0.0,
                    "status": "no_bursts"
                }
            
            # Вычисляем статистики
            durations = [burst["duration"] for burst in bursts]
            intensities = [burst["burst_intensity"] for burst in bursts]
            factors = [burst["burst_factor"] for burst in bursts]
            
            total_days = len(frequencies)
            burst_frequency = len(bursts) / (total_days / 30)  # Всплесков в месяц
            
            return {
                "total_bursts": len(bursts),
                "avg_duration": round(np.mean(durations), 2),
                "max_duration": max(durations),
                "avg_intensity": round(np.mean(intensities), 3),
                "max_intensity": round(max(intensities), 3),
                "avg_factor": round(np.mean(factors), 3),
                "max_factor": round(max(factors), 3),
                "burst_frequency": round(burst_frequency, 2),
                "status": "success"
            }
            
        except Exception as e:
            logger.error(f"Ошибка при анализе паттернов всплесков: {e}")
            return {
                "total_bursts": 0,
                "avg_duration": 0.0,
                "avg_intensity": 0.0,
                "avg_factor": 1.0,
                "burst_frequency": 0.0,
                "status": f"error: {str(e)}"
            }
    
    def adaptive_threshold(self, frequencies: List[float]) -> Dict[str, Union[float, str]]:
        """
        Адаптивно подбирает пороговое значение для детекции всплесков
        
        Args:
            frequencies: список частотностей
            
        Returns:
            dict с оптимальным пороговым множителем
        """
        if len(frequencies) < 10:
            return {
                "optimal_multiplier": self.default_threshold_multiplier,
                "status": "insufficient_data"
            }
        
        try:
            best_multiplier = self.default_threshold_multiplier
            best_score = -1
            
            # Тестируем различные множители
            multipliers = np.arange(1.0, 4.0, 0.2)
            
            for multiplier in multipliers:
                # Подсчитываем всплески
                bursts = self.detect_multiple_bursts(frequencies, multiplier)
                
                if len(bursts) == 0:
                    continue
                
                # Вычисляем score на основе качества всплесков
                # Хорошие всплески должны быть редкими, но значимыми
                total_days = len(frequencies)
                burst_rate = len(bursts) / total_days
                
                if burst_rate > 0.1:  # Слишком много всплесков
                    continue
                
                avg_intensity = np.mean([burst["burst_intensity"] for burst in bursts])
                
                # Score основан на балансе между редкостью и интенсивностью
                score = avg_intensity * (1 - burst_rate)
                
                if score > best_score:
                    best_score = score
                    best_multiplier = multiplier
            
            return {
                "optimal_multiplier": round(best_multiplier, 2),
                "score": round(best_score, 3),
                "status": "success"
            }
            
        except Exception as e:
            logger.error(f"Ошибка при адаптивном подборе порога: {e}")
            return {
                "optimal_multiplier": self.default_threshold_multiplier,
                "score": 0.0,
                "status": f"error: {str(e)}"
            }


# Функции для быстрого использования
def quick_burst_detection(frequencies: List[float], threshold_multiplier: float = 2.0) -> bool:
    """
    Быстрое определение наличия всплеска
    
    Args:
        frequencies: список частотностей
        threshold_multiplier: множитель для порога
        
    Returns:
        True если обнаружен всплеск, False иначе
    """
    detector = BurstDetector()
    result = detector.detect_burst(frequencies, threshold_multiplier)
    return result["is_burst"]


def quick_burst_score(frequencies: List[float], threshold_multiplier: float = 2.0) -> float:
    """
    Быстрое получение burst score
    
    Args:
        frequencies: список частотностей
        threshold_multiplier: множитель для порога
        
    Returns:
        burst score (0-10)
    """
    detector = BurstDetector()
    result = detector.detect_burst(frequencies, threshold_multiplier)
    return result["burst_score"]


def batch_burst_detection(keyword_frequencies: Dict[str, List[float]], 
                         threshold_multiplier: float = 2.0) -> Dict[str, Dict[str, Union[float, bool, str]]]:
    """
    Пакетное обнаружение всплесков для нескольких ключевых слов
    
    Args:
        keyword_frequencies: словарь {ключевое_слово: [частотности]}
        threshold_multiplier: множитель для порога
        
    Returns:
        словарь с результатами для каждого ключевого слова
    """
    detector = BurstDetector()
    results = {}
    
    for keyword, frequencies in keyword_frequencies.items():
        results[keyword] = detector.detect_burst(frequencies, threshold_multiplier)
    
    return results


if __name__ == "__main__":
    # Пример использования
    print("Тестирование Burst Detector...")
    
    # Тестовые данные с всплеском
    test_data = [5, 6, 7, 8, 7, 6, 50, 45, 10, 8, 7, 6, 5, 4]
    
    detector = BurstDetector()
    
    # Основное обнаружение всплеска
    result = detector.detect_burst(test_data, threshold_multiplier=2.0)
    print(f"\nBurst Detection результат:")
    print(f"Обнаружен всплеск: {result['is_burst']}")
    print(f"Burst score: {result['burst_score']}")
    print(f"Интенсивность: {result['burst_intensity']}")
    print(f"Фактор всплеска: {result['burst_factor']}")
    print(f"Порог: {result['threshold']}")
    print(f"Текущее значение: {result['current_value']}")
    print(f"Длительность: {result['burst_duration']} дней")
    print(f"Статус: {result['status']}")
    
    # Обнаружение множественных всплесков
    multiple_bursts = detector.detect_multiple_bursts(test_data, threshold_multiplier=2.0)
    print(f"\nОбнаруженные всплески:")
    for i, burst in enumerate(multiple_bursts):
        print(f"Всплеск {i+1}: дни {burst['start']}-{burst['end']}, "
              f"пик={burst['peak_value']}, интенсивность={burst['burst_intensity']}")
    
    # Анализ паттернов
    pattern_analysis = detector.analyze_burst_patterns(test_data)
    print(f"\nАнализ паттернов всплесков:")
    print(f"Всего всплесков: {pattern_analysis['total_bursts']}")
    print(f"Средняя длительность: {pattern_analysis['avg_duration']} дней")
    print(f"Средняя интенсивность: {pattern_analysis['avg_intensity']}")
    print(f"Частота всплесков: {pattern_analysis['burst_frequency']} в месяц")
    
    # Адаптивный порог
    adaptive_result = detector.adaptive_threshold(test_data)
    print(f"\nАдаптивный порог:")
    print(f"Оптимальный множитель: {adaptive_result['optimal_multiplier']}")
    print(f"Score: {adaptive_result['score']}")










