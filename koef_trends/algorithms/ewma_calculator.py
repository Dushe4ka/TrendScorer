"""
Модуль для расчета EWMA (Exponentially Weighted Moving Average)
Сглаживает временной ряд, придавая больший вес недавним данным.
Показывает тренд и направление изменения частотности.
"""

import numpy as np
from typing import List, Dict, Union, Optional, Tuple
import logging

# Настройка логирования
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class EWMACalculator:
    """Калькулятор EWMA для анализа трендов ключевых слов"""
    
    def __init__(self):
        self.default_alpha = 0.3  # Коэффициент сглаживания по умолчанию
        self.recommended_alphas = [0.1, 0.2, 0.3, 0.5, 0.7]  # Рекомендуемые значения альфа
    
    def calculate_ewma(self, 
                      frequencies: List[float], 
                      alpha: Optional[float] = None) -> Dict[str, Union[float, List[float], str]]:
        """
        Вычисляет EWMA для временного ряда частотности
        
        Args:
            frequencies: список частотностей (упоминаний) по времени
            alpha: коэффициент сглаживания (0 < alpha <= 1)
            
        Returns:
            dict с результатами расчета EWMA
        """
        if not frequencies or len(frequencies) < 1:
            return {
                "ewma_values": [],
                "current_ewma": 0.0,
                "alpha": 0.0,
                "trend_direction": "no_data",
                "trend_strength": 0.0,
                "status": "insufficient_data",
                "data_points": 0
            }
        
        try:
            # Устанавливаем альфа по умолчанию
            if alpha is None:
                alpha = self.default_alpha
            
            # Проверяем корректность альфа
            if not (0 < alpha <= 1):
                alpha = self.default_alpha
                logger.warning(f"Некорректное значение alpha, используется {alpha}")
            
            # Инициализируем EWMA первым значением
            ewma_values = [float(frequencies[0])]
            
            # Вычисляем EWMA для всех последующих значений
            for i in range(1, len(frequencies)):
                ewma_t = alpha * frequencies[i] + (1 - alpha) * ewma_values[i-1]
                ewma_values.append(ewma_t)
            
            current_ewma = ewma_values[-1]
            
            # Анализируем тренд
            trend_analysis = self._analyze_trend(ewma_values, frequencies)
            
            return {
                "ewma_values": [round(val, 3) for val in ewma_values],
                "current_ewma": round(current_ewma, 3),
                "alpha": alpha,
                "trend_direction": trend_analysis["direction"],
                "trend_strength": trend_analysis["strength"],
                "slope": trend_analysis["slope"],
                "data_points": len(frequencies),
                "status": "success"
            }
            
        except Exception as e:
            logger.error(f"Ошибка при вычислении EWMA: {e}")
            return {
                "ewma_values": [],
                "current_ewma": 0.0,
                "alpha": alpha or 0.0,
                "trend_direction": "error",
                "trend_strength": 0.0,
                "slope": 0.0,
                "data_points": len(frequencies),
                "status": f"error: {str(e)}"
            }
    
    def calculate_ewma_score(self, 
                           frequencies: List[float], 
                           alpha: Optional[float] = None,
                           baseline_window: int = 10) -> Dict[str, Union[float, str]]:
        """
        Вычисляет EWMA score как отклонение от базового уровня
        
        Args:
            frequencies: список частотностей
            alpha: коэффициент сглаживания
            baseline_window: размер окна для расчета базового уровня
            
        Returns:
            dict с EWMA score
        """
        if len(frequencies) < baseline_window:
            return {
                "ewma_score": 0.0,
                "current_ewma": 0.0,
                "baseline": 0.0,
                "deviation_percent": 0.0,
                "status": "insufficient_data"
            }
        
        try:
            # Вычисляем EWMA
            ewma_result = self.calculate_ewma(frequencies, alpha)
            
            if ewma_result["status"] != "success":
                return {
                    "ewma_score": 0.0,
                    "current_ewma": 0.0,
                    "baseline": 0.0,
                    "deviation_percent": 0.0,
                    "status": ewma_result["status"]
                }
            
            current_ewma = ewma_result["current_ewma"]
            
            # Вычисляем базовый уровень (среднее за baseline_window дней)
            baseline_data = frequencies[-baseline_window:]
            baseline = np.mean(baseline_data)
            
            # Вычисляем процентное отклонение
            if baseline > 0:
                deviation_percent = ((current_ewma - baseline) / baseline) * 100
                # Нормализуем score от -100 до +100
                ewma_score = min(100, max(-100, deviation_percent))
            else:
                deviation_percent = 0.0
                ewma_score = 0.0
            
            return {
                "ewma_score": round(ewma_score, 3),
                "current_ewma": current_ewma,
                "baseline": round(baseline, 3),
                "deviation_percent": round(deviation_percent, 3),
                "alpha": alpha or self.default_alpha,
                "baseline_window": baseline_window,
                "status": "success"
            }
            
        except Exception as e:
            logger.error(f"Ошибка при вычислении EWMA score: {e}")
            return {
                "ewma_score": 0.0,
                "current_ewma": 0.0,
                "baseline": 0.0,
                "deviation_percent": 0.0,
                "status": f"error: {str(e)}"
            }
    
    def calculate_multiple_ewma(self, 
                               frequencies: List[float], 
                               alphas: Optional[List[float]] = None) -> Dict[str, Dict[str, Union[float, str]]]:
        """
        Вычисляет EWMA с несколькими коэффициентами сглаживания
        
        Args:
            frequencies: список частотностей
            alphas: список коэффициентов сглаживания
            
        Returns:
            словарь с результатами для каждого альфа
        """
        if alphas is None:
            alphas = self.recommended_alphas
        
        results = {}
        
        for alpha in alphas:
            result = self.calculate_ewma(frequencies, alpha)
            results[f"alpha_{alpha}"] = result
        
        return results
    
    def _analyze_trend(self, ewma_values: List[float], original_values: List[float]) -> Dict[str, Union[str, float]]:
        """Анализирует направление и силу тренда"""
        if len(ewma_values) < 3:
            return {"direction": "insufficient_data", "strength": 0.0, "slope": 0.0}
        
        try:
            # Вычисляем наклон тренда (разность последних значений)
            recent_window = min(5, len(ewma_values))
            recent_ewma = ewma_values[-recent_window:]
            
            # Линейная регрессия для определения наклона
            x = np.arange(len(recent_ewma))
            slope = np.polyfit(x, recent_ewma, 1)[0]
            
            # Определяем направление тренда
            if slope > 0.5:
                direction = "strong_increasing"
                strength = min(1.0, slope / 2.0)
            elif slope > 0.1:
                direction = "increasing"
                strength = min(1.0, slope)
            elif slope < -0.5:
                direction = "strong_decreasing"
                strength = min(1.0, abs(slope) / 2.0)
            elif slope < -0.1:
                direction = "decreasing"
                strength = min(1.0, abs(slope))
            else:
                direction = "stable"
                strength = 0.0
            
            return {
                "direction": direction,
                "strength": round(strength, 3),
                "slope": round(slope, 3)
            }
            
        except Exception as e:
            logger.error(f"Ошибка при анализе тренда: {e}")
            return {"direction": "error", "strength": 0.0, "slope": 0.0}
    
    def find_optimal_alpha(self, frequencies: List[float]) -> Dict[str, Union[float, str]]:
        """
        Находит оптимальный коэффициент альфа для данного временного ряда
        
        Args:
            frequencies: список частотностей
            
        Returns:
            dict с оптимальным альфа и метриками
        """
        if len(frequencies) < 10:
            return {
                "optimal_alpha": self.default_alpha,
                "mse": 0.0,
                "status": "insufficient_data"
            }
        
        try:
            best_alpha = self.default_alpha
            best_mse = float('inf')
            
            # Тестируем различные значения альфа
            alphas_to_test = np.arange(0.1, 1.0, 0.1)
            
            for alpha in alphas_to_test:
                # Вычисляем EWMA
                ewma_result = self.calculate_ewma(frequencies, alpha)
                
                if ewma_result["status"] != "success":
                    continue
                
                ewma_values = ewma_result["ewma_values"]
                
                # Вычисляем MSE (Mean Squared Error)
                mse = np.mean([(frequencies[i] - ewma_values[i])**2 for i in range(len(frequencies))])
                
                if mse < best_mse:
                    best_mse = mse
                    best_alpha = alpha
            
            return {
                "optimal_alpha": round(best_alpha, 3),
                "mse": round(best_mse, 3),
                "status": "success"
            }
            
        except Exception as e:
            logger.error(f"Ошибка при поиске оптимального альфа: {e}")
            return {
                "optimal_alpha": self.default_alpha,
                "mse": 0.0,
                "status": f"error: {str(e)}"
            }


# Функции для быстрого использования
def quick_ewma(frequencies: List[float], alpha: float = 0.3) -> float:
    """
    Быстрый расчет текущего значения EWMA
    
    Args:
        frequencies: список частотностей
        alpha: коэффициент сглаживания
        
    Returns:
        текущее значение EWMA
    """
    calculator = EWMACalculator()
    result = calculator.calculate_ewma(frequencies, alpha)
    return result["current_ewma"]


def quick_ewma_score(frequencies: List[float], alpha: float = 0.3) -> float:
    """
    Быстрый расчет EWMA score
    
    Args:
        frequencies: список частотностей
        alpha: коэффициент сглаживания
        
    Returns:
        EWMA score
    """
    calculator = EWMACalculator()
    result = calculator.calculate_ewma_score(frequencies, alpha)
    return result["ewma_score"]


def batch_ewma(keyword_frequencies: Dict[str, List[float]], 
               alpha: float = 0.3) -> Dict[str, Dict[str, Union[float, str]]]:
    """
    Пакетный расчет EWMA для нескольких ключевых слов
    
    Args:
        keyword_frequencies: словарь {ключевое_слово: [частотности]}
        alpha: коэффициент сглаживания
        
    Returns:
        словарь с результатами для каждого ключевого слова
    """
    calculator = EWMACalculator()
    results = {}
    
    for keyword, frequencies in keyword_frequencies.items():
        results[keyword] = calculator.calculate_ewma_score(frequencies, alpha)
    
    return results


if __name__ == "__main__":
    # Пример использования
    print("Тестирование EWMA калькулятора...")
    
    # Тестовые данные с трендом
    test_data = [5, 6, 7, 8, 9, 10, 12, 15, 18, 20, 22, 25, 28, 30]
    
    calculator = EWMACalculator()
    
    # Основной расчет EWMA
    result = calculator.calculate_ewma(test_data, alpha=0.3)
    print(f"\nEWMA результат (alpha=0.3):")
    print(f"Текущий EWMA: {result['current_ewma']}")
    print(f"Направление тренда: {result['trend_direction']}")
    print(f"Сила тренда: {result['trend_strength']}")
    print(f"Наклон: {result['slope']}")
    print(f"Статус: {result['status']}")
    
    # EWMA score
    score_result = calculator.calculate_ewma_score(test_data, alpha=0.3)
    print(f"\nEWMA Score:")
    print(f"Score: {score_result['ewma_score']}")
    print(f"Текущий EWMA: {score_result['current_ewma']}")
    print(f"Базовый уровень: {score_result['baseline']}")
    print(f"Отклонение: {score_result['deviation_percent']}%")
    
    # Оптимальный альфа
    optimal_result = calculator.find_optimal_alpha(test_data)
    print(f"\nОптимальный альфа:")
    print(f"Альфа: {optimal_result['optimal_alpha']}")
    print(f"MSE: {optimal_result['mse']}")
    
    # Множественные альфа
    multi_result = calculator.calculate_multiple_ewma(test_data, [0.1, 0.3, 0.5])
    print(f"\nРезультаты для разных альфа:")
    for alpha_key, alpha_result in multi_result.items():
        print(f"{alpha_key}: EWMA = {alpha_result['current_ewma']}, тренд = {alpha_result['trend_direction']}")










