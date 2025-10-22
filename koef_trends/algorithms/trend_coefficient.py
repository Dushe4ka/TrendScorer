"""
Простой модуль для быстрого расчета коэффициента трендовости
Объединяет все три алгоритма в одну функцию
"""

from .z_score_calculator import ZScoreCalculator
from .ewma_calculator import EWMACalculator
from .burst_detector import BurstDetector
from typing import List, Dict, Union


class TrendCoefficientCalculator:
    """Калькулятор общего коэффициента трендовости"""
    
    def __init__(self):
        self.z_calculator = ZScoreCalculator()
        self.ewma_calculator = EWMACalculator()
        self.burst_detector = BurstDetector()
        
        # Весовые коэффициенты для объединения алгоритмов
        self.weights = {
            "z_score": 0.4,      # 40% - статистическая значимость
            "ewma": 0.35,        # 35% - тренд
            "burst": 0.25        # 25% - всплеск
        }
    
    def calculate_trend_coefficient(self, 
                                   frequencies: List[float],
                                   z_window_size: int = 7,
                                   ewma_alpha: float = 0.3,
                                   burst_threshold: float = 2.0) -> Dict[str, Union[float, Dict]]:
        """
        Вычисляет общий коэффициент трендовости от 0 до 1
        
        Args:
            frequencies: список частотностей (упоминаний) по времени
            z_window_size: размер окна для Z-score
            ewma_alpha: коэффициент сглаживания для EWMA
            burst_threshold: множитель порога для burst detection
            
        Returns:
            dict с общим коэффициентом и деталями
        """
        if not frequencies or len(frequencies) < 3:
            return {
                "trend_coefficient": 0.0,
                "level": "very_low",
                "recommendation": "insufficient_data",
                "components": {
                    "z_score": 0.0,
                    "ewma": 0.0,
                    "burst": 0.0
                },
                "details": {
                    "z_score": {"status": "insufficient_data"},
                    "ewma": {"status": "insufficient_data"},
                    "burst": {"status": "insufficient_data"}
                }
            }
        
        try:
            # Вычисляем все метрики
            z_result = self.z_calculator.calculate_z_score(frequencies, z_window_size)
            ewma_result = self.ewma_calculator.calculate_ewma_score(frequencies, ewma_alpha)
            burst_result = self.burst_detector.detect_burst(frequencies, burst_threshold)
            
            # Нормализуем в коэффициенты от 0 до 1
            z_coeff = min(1.0, max(0, (z_result.get('z_score', 0) + 3) / 6))
            ewma_coeff = min(1.0, max(0, (ewma_result.get('ewma_score', 0) + 100) / 200))
            burst_coeff = burst_result.get('burst_score', 0) / 10.0
            
            # Вычисляем общий коэффициент
            trend_coefficient = (
                z_coeff * self.weights["z_score"] +
                ewma_coeff * self.weights["ewma"] +
                burst_coeff * self.weights["burst"]
            )
            
            # Определяем уровень трендовости
            if trend_coefficient >= 0.8:
                level = "very_high"
                recommendation = "vectorize"
            elif trend_coefficient >= 0.6:
                level = "high"
                recommendation = "vectorize"
            elif trend_coefficient >= 0.4:
                level = "medium"
                recommendation = "monitor"
            elif trend_coefficient >= 0.2:
                level = "low"
                recommendation = "ignore"
            else:
                level = "very_low"
                recommendation = "ignore"
            
            return {
                "trend_coefficient": round(trend_coefficient, 4),
                "level": level,
                "recommendation": recommendation,
                "components": {
                    "z_score": round(z_coeff, 4),
                    "ewma": round(ewma_coeff, 4),
                    "burst": round(burst_coeff, 4)
                },
                "details": {
                    "z_score": z_result,
                    "ewma": ewma_result,
                    "burst": burst_result
                }
            }
            
        except Exception as e:
            return {
                "trend_coefficient": 0.0,
                "level": "error",
                "recommendation": "error",
                "error": str(e),
                "components": {
                    "z_score": 0.0,
                    "ewma": 0.0,
                    "burst": 0.0
                }
            }
    
    def batch_calculate(self, 
                       keyword_frequencies: Dict[str, List[float]]) -> Dict[str, Dict[str, Union[float, str]]]:
        """
        Пакетный расчет коэффициентов трендовости для нескольких ключевых слов
        
        Args:
            keyword_frequencies: словарь {ключевое_слово: [частотности]}
            
        Returns:
            словарь с результатами для каждого ключевого слова
        """
        results = {}
        
        for keyword, frequencies in keyword_frequencies.items():
            results[keyword] = self.calculate_trend_coefficient(frequencies)
        
        return results
    
    def get_trending_keywords(self, 
                             keyword_frequencies: Dict[str, List[float]], 
                             threshold: float = 0.6) -> List[Dict[str, Union[str, float]]]:
        """
        Получает список трендовых ключевых слов выше порога
        
        Args:
            keyword_frequencies: словарь {ключевое_слово: [частотности]}
            threshold: минимальный коэффициент трендовости
            
        Returns:
            список трендовых ключевых слов, отсортированный по убыванию
        """
        results = self.batch_calculate(keyword_frequencies)
        
        trending = []
        for keyword, data in results.items():
            if data["trend_coefficient"] >= threshold:
                trending.append({
                    "keyword": keyword,
                    "trend_coefficient": data["trend_coefficient"],
                    "level": data["level"],
                    "recommendation": data["recommendation"]
                })
        
        # Сортируем по убыванию коэффициента
        trending.sort(key=lambda x: x["trend_coefficient"], reverse=True)
        
        return trending


# Функции для быстрого использования
def quick_trend_coefficient(frequencies: List[float]) -> float:
    """
    Быстрый расчет коэффициента трендовости
    
    Args:
        frequencies: список частотностей
        
    Returns:
        коэффициент трендовости от 0 до 1
    """
    calculator = TrendCoefficientCalculator()
    result = calculator.calculate_trend_coefficient(frequencies)
    return result["trend_coefficient"]


def is_trending(frequencies: List[float], threshold: float = 0.6) -> bool:
    """
    Проверяет, является ли ключевое слово трендовым
    
    Args:
        frequencies: список частотностей
        threshold: пороговое значение
        
    Returns:
        True если трендовое, False иначе
    """
    coefficient = quick_trend_coefficient(frequencies)
    return coefficient >= threshold


def get_trend_level(frequencies: List[float]) -> str:
    """
    Получает уровень трендовости
    
    Args:
        frequencies: список частотностей
        
    Returns:
        уровень трендовости (very_high, high, medium, low, very_low)
    """
    calculator = TrendCoefficientCalculator()
    result = calculator.calculate_trend_coefficient(frequencies)
    return result["level"]


if __name__ == "__main__":
    # Пример использования
    print("Тестирование Trend Coefficient Calculator...")
    
    # Тестовые данные
    test_data = [5, 6, 7, 8, 7, 6, 50, 45, 10, 8]
    
    calculator = TrendCoefficientCalculator()
    
    # Основной расчет
    result = calculator.calculate_trend_coefficient(test_data)
    print(result)
    
    print(f"\nРезультат анализа:")
    print(f"🎯 Коэффициент трендовости: {result['trend_coefficient']}")
    print(f"📊 Уровень: {result['level']}")
    print(f"💡 Рекомендация: {result['recommendation']}")
    
    print(f"\nКомпоненты:")
    print(f"Z-Score: {result['components']['z_score']}")
    print(f"EWMA: {result['components']['ewma']}")
    print(f"Burst: {result['components']['burst']}")
    
    # Быстрые функции
    print(f"\nБыстрые функции:")
    print(f"Коэффициент: {quick_trend_coefficient(test_data)}")
    print(f"Трендовое: {is_trending(test_data)}")
    print(f"Уровень: {get_trend_level(test_data)}")
    
    # Пакетный анализ
    print(f"\nПакетный анализ:")
    keywords_data = {
        "путин": [5, 6, 7, 8, 7, 6, 50, 45, 10, 8],
        "биткоин": [2, 3, 4, 5, 8, 12, 15, 18, 20, 22],
        "экономика": [3, 4, 3, 5, 4, 6, 5, 7, 6, 8]
    }
    
    trending_keywords = calculator.get_trending_keywords(keywords_data, threshold=0.3)
    
    print(f"Трендовые ключевые слова:")
    for item in trending_keywords:
        print(f"- {item['keyword']}: {item['trend_coefficient']:.3f} ({item['level']})")









