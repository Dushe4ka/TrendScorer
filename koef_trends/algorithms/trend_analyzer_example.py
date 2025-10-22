"""
Пример использования алгоритмов анализа трендов
Показывает как получить коэффициенты трендовости для ваших данных
"""

from .z_score_calculator import ZScoreCalculator
from .ewma_calculator import EWMACalculator
from .burst_detector import BurstDetector

def analyze_trends_example():
    """Пример анализа трендов для ключевого слова"""
    
    print("=" * 60)
    print("АНАЛИЗ ТРЕНДОВ ДЛЯ КЛЮЧЕВОГО СЛОВА")
    print("=" * 60)
    
    # === ВАШИ ДАННЫЕ ===
    # Замените эти данные на реальные частотности вашего ключевого слова
    # Например, количество упоминаний "путин" по дням за последние 2 недели
    keyword_frequencies = [5, 6, 7, 8, 7, 6, 50, 45, 10, 8, 7, 6, 5, 4]
    keyword_name = "путин"
    
    print(f"Ключевое слово: '{keyword_name}'")
    print(f"Данные за {len(keyword_frequencies)} дней: {keyword_frequencies}")
    print(f"Последнее значение: {keyword_frequencies[-1]} упоминаний")
    
    # Инициализируем калькуляторы
    z_calculator = ZScoreCalculator()
    ewma_calculator = EWMACalculator()
    burst_detector = BurstDetector()
    
    print("\n" + "=" * 60)
    print("1. Z-SCORE АНАЛИЗ")
    print("=" * 60)
    
    # Z-Score анализ
    z_result = z_calculator.calculate_z_score(keyword_frequencies, window_size=7)
    
    print(f"Z-Score коэффициент: {z_result['z_score']}")
    print(f"Текущее значение: {z_result['current_value']}")
    print(f"Среднее за период: {z_result['mean']}")
    print(f"Стандартное отклонение: {z_result['std_dev']}")
    print(f"Уровень значимости: {z_result['significance_level']}")
    
    # Нормализуем Z-score в коэффициент трендовости (0-1)
    z_trend_coefficient = min(1.0, max(0, (z_result['z_score'] + 3) / 6))
    print(f"🎯 Z-Score коэффициент трендовости: {z_trend_coefficient:.3f}")
    
    print("\n" + "=" * 60)
    print("2. EWMA АНАЛИЗ")
    print("=" * 60)
    
    # EWMA анализ
    ewma_result = ewma_calculator.calculate_ewma_score(keyword_frequencies, alpha=0.3)
    
    print(f"EWMA Score: {ewma_result['ewma_score']}")
    print(f"Текущий EWMA: {ewma_result['current_ewma']}")
    print(f"Базовый уровень: {ewma_result['baseline']}")
    print(f"Отклонение: {ewma_result['deviation_percent']}%")
    
    # Нормализуем EWMA score в коэффициент трендовости (0-1)
    ewma_trend_coefficient = min(1.0, max(0, (ewma_result['ewma_score'] + 100) / 200))
    print(f"🎯 EWMA коэффициент трендовости: {ewma_trend_coefficient:.3f}")
    
    print("\n" + "=" * 60)
    print("3. BURST DETECTION АНАЛИЗ")
    print("=" * 60)
    
    # Burst Detection анализ
    burst_result = burst_detector.detect_burst(keyword_frequencies, threshold_multiplier=2.0)
    
    print(f"Обнаружен всплеск: {burst_result['is_burst']}")
    print(f"Burst Score: {burst_result['burst_score']}")
    print(f"Интенсивность всплеска: {burst_result['burst_intensity']}")
    print(f"Фактор всплеска: {burst_result['burst_factor']}")
    print(f"Пороговое значение: {burst_result['threshold']}")
    print(f"Длительность всплеска: {burst_result['burst_duration']} дней")
    
    # Нормализуем Burst score в коэффициент трендовости (0-1)
    burst_trend_coefficient = burst_result['burst_score'] / 10.0
    print(f"🎯 Burst коэффициент трендовости: {burst_trend_coefficient:.3f}")
    
    print("\n" + "=" * 60)
    print("4. ОБЩИЙ КОЭФФИЦИЕНТ ТРЕНДОВОСТИ")
    print("=" * 60)
    
    # Вычисляем общий коэффициент трендовости
    weights = {
        "z_score": 0.4,      # 40% - статистическая значимость
        "ewma": 0.35,        # 35% - тренд
        "burst": 0.25        # 25% - всплеск
    }
    
    combined_trend_coefficient = (
        z_trend_coefficient * weights["z_score"] +
        ewma_trend_coefficient * weights["ewma"] +
        burst_trend_coefficient * weights["burst"]
    )
    
    print(f"Z-Score коэффициент: {z_trend_coefficient:.3f} (вес: {weights['z_score']*100}%)")
    print(f"EWMA коэффициент: {ewma_trend_coefficient:.3f} (вес: {weights['ewma']*100}%)")
    print(f"Burst коэффициент: {burst_trend_coefficient:.3f} (вес: {weights['burst']*100}%)")
    print(f"\n🎯 ОБЩИЙ КОЭФФИЦИЕНТ ТРЕНДОВОСТИ: {combined_trend_coefficient:.3f}")
    
    # Определяем уровень трендовости (шкала 0-1)
    if combined_trend_coefficient >= 0.8:
        trend_level = "ОЧЕНЬ ВЫСОКИЙ"
    elif combined_trend_coefficient >= 0.6:
        trend_level = "ВЫСОКИЙ"
    elif combined_trend_coefficient >= 0.4:
        trend_level = "СРЕДНИЙ"
    elif combined_trend_coefficient >= 0.2:
        trend_level = "НИЗКИЙ"
    else:
        trend_level = "ОЧЕНЬ НИЗКИЙ"
    
    print(f"📊 УРОВЕНЬ ТРЕНДОВОСТИ: {trend_level}")
    
    # Рекомендации
    print("\n" + "=" * 60)
    print("5. РЕКОМЕНДАЦИИ")
    print("=" * 60)
    
    if combined_trend_coefficient >= 0.6:
        print("✅ Ключевое слово в ТРЕНДЕ! Рекомендуется:")
        print("   - Векторизовать новости с этим ключевым словом")
        print("   - Добавить в список трендовых тем")
        print("   - Увеличить приоритет в анализе")
    elif combined_trend_coefficient >= 0.4:
        print("⚠️  Ключевое слово показывает СРЕДНЮЮ активность")
        print("   - Мониторить развитие тренда")
        print("   - Рассмотреть для векторизации при наличии места")
    else:
        print("❌ Ключевое слово НЕ в тренде")
        print("   - Исключить из трендового анализа")
        print("   - Не векторизовать")


def analyze_multiple_keywords():
    """Пример анализа нескольких ключевых слов"""
    
    print("\n" + "=" * 80)
    print("АНАЛИЗ НЕСКОЛЬКИХ КЛЮЧЕВЫХ СЛОВ")
    print("=" * 80)
    
    # Словарь с данными по нескольким ключевым словам
    keywords_data = {
        "путин": [5, 6, 7, 8, 7, 6, 50, 45, 10, 8, 7, 6, 5, 4],
        "биткоин": [2, 3, 4, 5, 8, 12, 15, 18, 20, 22, 25, 28, 30, 32],
        "война": [10, 12, 15, 18, 20, 22, 25, 28, 30, 32, 35, 38, 40, 42],
        "экономика": [3, 4, 3, 5, 4, 6, 5, 7, 6, 8, 7, 9, 8, 10]
    }
    
    # Инициализируем калькуляторы
    z_calculator = ZScoreCalculator()
    ewma_calculator = EWMACalculator()
    burst_detector = BurstDetector()
    
    results = {}
    
    for keyword, frequencies in keywords_data.items():
        print(f"\n--- {keyword.upper()} ---")
        
        # Вычисляем все коэффициенты
        z_result = z_calculator.calculate_z_score(frequencies, window_size=7)
        ewma_result = ewma_calculator.calculate_ewma_score(frequencies, alpha=0.3)
        burst_result = burst_detector.detect_burst(frequencies, threshold_multiplier=2.0)
        
        # Нормализуем в коэффициенты трендовости (0-1)
        z_coeff = min(1.0, max(0, (z_result['z_score'] + 3) / 6))
        ewma_coeff = min(1.0, max(0, (ewma_result['ewma_score'] + 100) / 200))
        burst_coeff = burst_result['burst_score'] / 10.0
        
        # Общий коэффициент
        combined_coeff = (z_coeff * 0.4 + ewma_coeff * 0.35 + burst_coeff * 0.25)
        
        results[keyword] = {
            'combined_coefficient': combined_coeff,
            'z_score': z_coeff,
            'ewma': ewma_coeff,
            'burst': burst_coeff,
            'last_value': frequencies[-1]
        }
        
        print(f"Z-Score: {z_coeff:.3f} | EWMA: {ewma_coeff:.3f} | Burst: {burst_coeff:.3f}")
        print(f"🎯 ОБЩИЙ КОЭФФИЦИЕНТ: {combined_coeff:.3f}")
    
    # Сортируем по общему коэффициенту
    sorted_keywords = sorted(results.items(), key=lambda x: x[1]['combined_coefficient'], reverse=True)
    
    print(f"\n" + "=" * 80)
    print("ТОП ТРЕНДОВЫХ КЛЮЧЕВЫХ СЛОВ (по убыванию)")
    print("=" * 80)
    
    for i, (keyword, data) in enumerate(sorted_keywords, 1):
        print(f"{i}. {keyword}: {data['combined_coefficient']:.3f} "
              f"(последнее значение: {data['last_value']})")


if __name__ == "__main__":
    # Анализ одного ключевого слова
    analyze_trends_example()
    
    # Анализ нескольких ключевых слов
    analyze_multiple_keywords()
    
    print(f"\n" + "=" * 80)
    print("КАК ИСПОЛЬЗОВАТЬ В СВОЕМ КОДЕ:")
    print("=" * 80)
    print("""
    # 1. Импортируйте модули
    from z_score_calculator import ZScoreCalculator
    from ewma_calculator import EWMACalculator  
    from burst_detector import BurstDetector
    
    # 2. Инициализируйте калькуляторы
    z_calc = ZScoreCalculator()
    ewma_calc = EWMACalculator()
    burst_det = BurstDetector()
    
    # 3. Ваши данные (частотности по дням)
    frequencies = [5, 6, 7, 8, 7, 6, 50, 45, 10, 8]
    
    # 4. Вычисляйте коэффициенты
    z_result = z_calc.calculate_z_score(frequencies)
    ewma_result = ewma_calc.calculate_ewma_score(frequencies)
    burst_result = burst_det.detect_burst(frequencies)
    
    # 5. Получайте коэффициенты трендовости (0-1)
    z_coeff = min(1.0, max(0, (z_result['z_score'] + 3) / 6))
    ewma_coeff = min(1.0, max(0, (ewma_result['ewma_score'] + 100) / 200))
    burst_coeff = burst_result['burst_score'] / 10.0
    
    # 6. Общий коэффициент
    combined = z_coeff * 0.4 + ewma_coeff * 0.35 + burst_coeff * 0.25
    """)
