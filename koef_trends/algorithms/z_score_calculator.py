"""
Модуль для расчета Z-score (стандартизованной оценки)
Показывает, на сколько стандартных отклонений текущая частотность 
отличается от среднего значения за определенный период.
"""

import numpy as np
from typing import List, Dict, Union, Optional
from datetime import datetime, timedelta
import logging

# Настройка логирования
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class ZScoreCalculator:
    """Калькулятор Z-score для анализа трендов ключевых слов"""
    
    def __init__(self):
        self.default_window_days = 14
    
    def calculate_z_score(self, 
                         frequencies: List[float], 
                         window_size: Optional[int] = None) -> Dict[str, Union[float, int, str]]:
        """
        Вычисляет Z-score для временного ряда частотности
        
        Args:
            frequencies: список частотностей (упоминаний) по времени
            window_size: размер окна для расчета (если None, используется весь ряд)
            
        Returns:
            dict с результатами расчета Z-score
        """
        if not frequencies or len(frequencies) < 2:
            return {
                "z_score": 0.0,
                "current_value": 0,
                "mean": 0.0,
                "std_dev": 0.0,
                "status": "insufficient_data",
                "data_points": len(frequencies) if frequencies else 0
            }
        
        try:
            # Определяем размер окна
            if window_size is None:
                window_size = len(frequencies) - 1  # Используем все данные кроме последнего
            
            # Ограничиваем размер окна
            window_size = min(window_size, len(frequencies) - 1)
            
            if window_size < 1:
                return {
                    "z_score": 0.0,
                    "current_value": frequencies[-1],
                    "mean": 0.0,
                    "std_dev": 0.0,
                    "status": "insufficient_window",
                    "data_points": len(frequencies)
                }
            
            # Разделяем данные на исторические и текущие
            historical_data = frequencies[-window_size-1:-1]  # Данные для расчета статистик
            current_value = frequencies[-1]  # Текущее значение
            
            # Вычисляем статистики
            mean_value = np.mean(historical_data)
            std_dev = np.std(historical_data, ddof=1)  # Выборочное стандартное отклонение
            
            # Проверяем на нулевое стандартное отклонение
            if std_dev == 0:
                return {
                    "z_score": 0.0,
                    "current_value": current_value,
                    "mean": mean_value,
                    "std_dev": 0.0,
                    "status": "no_variance",
                    "data_points": len(frequencies)
                }
            
            # Вычисляем Z-score
            z_score = (current_value - mean_value) / std_dev
            
            # Определяем уровень значимости
            significance_level = self._get_significance_level(z_score)
            
            return {
                "z_score": round(z_score, 3),
                "current_value": current_value,
                "mean": round(mean_value, 3),
                "std_dev": round(std_dev, 3),
                "significance_level": significance_level,
                "window_size": window_size,
                "data_points": len(frequencies),
                "status": "success"
            }
            
        except Exception as e:
            logger.error(f"Ошибка при вычислении Z-score: {e}")
            return {
                "z_score": 0.0,
                "current_value": frequencies[-1] if frequencies else 0,
                "mean": 0.0,
                "std_dev": 0.0,
                "status": f"error: {str(e)}",
                "data_points": len(frequencies)
            }
    
    def calculate_rolling_z_score(self, 
                                 frequencies: List[float], 
                                 window_size: int = 14) -> List[Dict[str, Union[float, int, str]]]:
        """
        Вычисляет скользящий Z-score для всего временного ряда
        
        Args:
            frequencies: список частотностей
            window_size: размер окна для расчета
            
        Returns:
            список результатов Z-score для каждого временного момента
        """
        if len(frequencies) < window_size + 1:
            return []
        
        results = []
        
        for i in range(window_size, len(frequencies)):
            window_data = frequencies[i-window_size:i+1]
            result = self.calculate_z_score(window_data, window_size)
            result["position"] = i
            results.append(result)
        
        return results
    
    def _get_significance_level(self, z_score: float) -> str:
        """Определяет уровень статистической значимости Z-score"""
        abs_z = abs(z_score)
        
        if abs_z >= 3.0:
            return "very_high"
        elif abs_z >= 2.5:
            return "high"
        elif abs_z >= 2.0:
            return "medium"
        elif abs_z >= 1.5:
            return "low"
        else:
            return "very_low"
    
    def analyze_trend_direction(self, frequencies: List[float], window_size: int = 7) -> Dict[str, Union[float, str]]:
        """
        Анализирует направление тренда на основе Z-score
        
        Args:
            frequencies: список частотностей
            window_size: размер окна для анализа
            
        Returns:
            dict с анализом тренда
        """
        if len(frequencies) < window_size * 2:
            return {"trend": "insufficient_data", "strength": 0.0}
        
        # Вычисляем Z-score для последних нескольких точек
        recent_z_scores = []
        
        for i in range(window_size, min(len(frequencies), window_size * 3)):
            window_data = frequencies[i-window_size:i+1]
            z_result = self.calculate_z_score(window_data, window_size)
            recent_z_scores.append(z_result["z_score"])
        
        if not recent_z_scores:
            return {"trend": "insufficient_data", "strength": 0.0}
        
        # Анализируем направление тренда
        avg_z_score = np.mean(recent_z_scores)
        
        if avg_z_score > 1.0:
            trend = "strong_increasing"
            strength = min(1.0, avg_z_score / 3.0)
        elif avg_z_score > 0.5:
            trend = "increasing"
            strength = min(1.0, avg_z_score / 2.0)
        elif avg_z_score < -1.0:
            trend = "strong_decreasing"
            strength = min(1.0, abs(avg_z_score) / 3.0)
        elif avg_z_score < -0.5:
            trend = "decreasing"
            strength = min(1.0, abs(avg_z_score) / 2.0)
        else:
            trend = "stable"
            strength = 0.0
        
        return {
            "trend": trend,
            "strength": round(strength, 3),
            "avg_z_score": round(avg_z_score, 3),
            "data_points": len(recent_z_scores)
        }


# Функции для быстрого использования
def quick_z_score(frequencies: List[float], window_size: int = 14) -> float:
    """
    Быстрый расчет Z-score для списка частотностей
    
    Args:
        frequencies: список частотностей
        window_size: размер окна
        
    Returns:
        Z-score значение
    """
    calculator = ZScoreCalculator()
    result = calculator.calculate_z_score(frequencies, window_size)
    return result["z_score"]


def batch_z_score(keyword_frequencies: Dict[str, List[float]], 
                  window_size: int = 14) -> Dict[str, Dict[str, Union[float, int, str]]]:
    """
    Пакетный расчет Z-score для нескольких ключевых слов
    
    Args:
        keyword_frequencies: словарь {ключевое_слово: [частотности]}
        window_size: размер окна
        
    Returns:
        словарь с результатами для каждого ключевого слова
    """
    calculator = ZScoreCalculator()
    results = {}
    
    for keyword, frequencies in keyword_frequencies.items():
        results[keyword] = calculator.calculate_z_score(frequencies, window_size)
    
    return results


if __name__ == "__main__":
    # Пример использования
    print("Тестирование Z-score калькулятора...")
    
    # Тестовые данные с всплеском
    test_data = [5, 6, 7, 8, 7, 6, 50, 45, 10, 8]
    
    calculator = ZScoreCalculator()
    
    # Основной расчет
    result = calculator.calculate_z_score(test_data, window_size=7)
    print(f"\nZ-score результат:")
    print(f"Z-score: {result['z_score']}")
    print(f"Текущее значение: {result['current_value']}")
    print(f"Среднее: {result['mean']}")
    print(f"Стандартное отклонение: {result['std_dev']}")
    print(f"Уровень значимости: {result['significance_level']}")
    print(f"Статус: {result['status']}")
    
    # Анализ тренда
    trend_result = calculator.analyze_trend_direction(test_data)
    print(f"\nАнализ тренда:")
    print(f"Тренд: {trend_result['trend']}")
    print(f"Сила тренда: {trend_result['strength']}")
    
    # Скользящий Z-score
    rolling_results = calculator.calculate_rolling_z_score(test_data, window_size=5)
    print(f"\nСкользящий Z-score (последние 3 значения):")
    for result in rolling_results[-3:]:
        print(f"Позиция {result['position']}: Z-score = {result['z_score']:.3f}")
